@echo off
REM PC Remote - installer for Windows.
REM Run as Administrator (right-click > Run as administrator).
REM It: checks Python, creates config + token, opens the firewall for the
REM private network only, and starts the agent automatically at every logon.

setlocal
set "DIR=%~dp0"
set "DIR=%DIR:~0,-1%"

where py >nul 2>nul
if %errorlevel%==0 (set "PYW=pyw -3") else (
  for /f "delims=" %%i in ('where pythonw 2^>nul') do set "PYW=%%i"
)
if not defined PYW (
  echo [!] Python 3 was not found. Install it from https://www.python.org/downloads/
  echo     and tick "Add python.exe to PATH", then run this file again.
  pause
  exit /b 1
)

echo [1/4] Creating config and access token...
if "%PYW%"=="pyw -3" (py -3 "%DIR%\remote_agent.py" --init) else ("%PYW%" "%DIR%\remote_agent.py" --init)

echo [2/4] Opening firewall port 8765 on PRIVATE networks only...
netsh advfirewall firewall delete rule name="PC Remote Agent" >nul 2>nul
netsh advfirewall firewall add rule name="PC Remote Agent" dir=in action=allow protocol=TCP localport=8765 profile=private

echo [3/4] Registering auto-start at logon...
if "%PYW%"=="pyw -3" (set "RUNCMD=py -3 \"%DIR%\remote_agent.py\"") else (set "RUNCMD=\"%PYW%\" \"%DIR%\remote_agent.py\"")
schtasks /Create /TN "PCRemoteAgent" /TR "%RUNCMD%" /SC ONLOGON /RL HIGHEST /F

echo [4/4] Starting the agent now...
schtasks /Run /TN "PCRemoteAgent"

echo.
echo Done. Open the access token shown above in the phone app (Settings).
echo Address to type on the phone: http://PC-IP:8765   (the PC's IP on the shared network)
echo.
pause
endlocal
