-- Kick Zoo: come-back rewards (daily streak, play-time gifts), quests, codes,
-- rebirth and the little "+$123" pops. The server side is in KickZooServer
-- (ExtrasFn). Kept in its own script so the main client stays small.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local SoundService = game:GetService("SoundService")
local HttpService = game:GetService("HttpService")

local player = Players.LocalPlayer
local Shared = ReplicatedStorage:WaitForChild("KickZoo")
local Config = require(Shared:WaitForChild("Config"))
local Remotes = Shared:WaitForChild("Remotes")
local ExtrasFn = Remotes:WaitForChild("ExtrasFn")
local AnnounceFx = Remotes:WaitForChild("Announce")

local FONT = Enum.Font.FredokaOne
local TITLE = Enum.Font.LuckiestGuy
local WHITE = Color3.new(1, 1, 1)
local BLACK = Color3.new(0, 0, 0)
local GREEN = Color3.fromRGB(80, 220, 90)

local function new(class, props, children)
	local o = Instance.new(class)
	for k, v in pairs(props or {}) do
		if k ~= "Parent" then
			o[k] = v
		end
	end
	for _, c in ipairs(children or {}) do
		c.Parent = o
	end
	if props and props.Parent then
		o.Parent = props.Parent
	end
	return o
end
local function corner(r)
	return new("UICorner", { CornerRadius = UDim.new(0, r or 14) })
end
local function stroke(t, color)
	return new("UIStroke", { Thickness = t or 3, Color = color or BLACK, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual })
end
local function label(props)
	local st = props.StrokeT or 2
	props.StrokeT = nil
	props.BackgroundTransparency = 1
	props.Font = props.Font or FONT
	props.TextColor3 = props.TextColor3 or WHITE
	props.TextScaled = props.TextScaled ~= false
	return new("TextLabel", props, st > 0 and { stroke(st) } or {})
end
local function button(props, color)
	props.Font = props.Font or TITLE
	props.TextScaled = true
	props.TextColor3 = props.TextColor3 or WHITE
	props.BackgroundColor3 = color
	props.AutoButtonColor = true
	return new("TextButton", props, { corner(12), stroke(3), new("UIPadding", { PaddingTop = UDim.new(0, 6), PaddingBottom = UDim.new(0, 6), PaddingLeft = UDim.new(0, 6), PaddingRight = UDim.new(0, 6) }),
		new("UIGradient", { Rotation = 90, Color = ColorSequence.new(WHITE, Color3.fromRGB(200, 200, 200)) }) })
end

local gui = new("ScreenGui", { Name = "KickZooExtras", ResetOnSpawn = false, DisplayOrder = 5, Parent = player:WaitForChild("PlayerGui") })
-- small screens (phones): panels shrink so they still fit
local function fitPanel(f)
	local cam = workspace.CurrentCamera
	local function fit()
		local vs = cam.ViewportSize
		local sc = f:FindFirstChild("Fit") or new("UIScale", { Name = "Fit", Parent = f })
		sc.Scale = math.min(1, (vs.Y - 40) / f.Size.Y.Offset, (vs.X - 40) / f.Size.X.Offset)
	end
	fit()
	cam:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
end

-- short UI sounds (free Roblox library sounds)
local SOUNDS = { claim = "rbxassetid://91735091370012", click = "rbxassetid://76833399557686", rebirth = "rbxassetid://100288208393628" }
local function play(name)
	local id = SOUNDS[name]
	if not id or id == "" then
		return
	end
	local s = new("Sound", { SoundId = id, Volume = 0.5, Parent = SoundService })
	s:Play()
	s.Ended:Once(function()
		s:Destroy()
	end)
	task.delay(6, function()
		if s.Parent then
			s:Destroy()
		end
	end)
end

-- a big number that pops up and floats away: "+$12.5K"
local function pop(text, color, offset)
	local l = label({ Text = text, Font = TITLE, Size = UDim2.fromOffset(420, 64), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.45, offset or 0), TextColor3 = color, StrokeT = 4, Rotation = math.random(-6, 6), Parent = gui })
	local sc = new("UIScale", { Scale = 0.2, Parent = l })
	TweenService:Create(sc, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	task.delay(0.9, function()
		TweenService:Create(l, TweenInfo.new(0.7, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = l.Position - UDim2.fromOffset(0, 120), TextTransparency = 1 }):Play()
		local st = l:FindFirstChildOfClass("UIStroke")
		if st then
			TweenService:Create(st, TweenInfo.new(0.7), { Transparency = 1 }):Play()
		end
		task.delay(0.8, function()
			l:Destroy()
		end)
	end)
end

local BOOST_NAME = { luck = "LUCK", money = "MONEY", power = "POWER" }
local function showGot(got)
	if type(got) ~= "table" then
		return
	end
	play("claim")
	local y = 0
	if got.cash and got.cash > 0 then
		pop("+$" .. Config.format(got.cash), GREEN, y)
		y = y + 66
	end
	if got.strength and got.strength > 0 then
		pop("+" .. Config.format(got.strength) .. " 💪", Color3.fromRGB(80, 200, 255), y)
		y = y + 66
	end
	if got.boost then
		pop(BOOST_NAME[got.boost] .. " BOOST!", Color3.fromRGB(255, 210, 60), y)
	end
end

local function rewardText(r, ignoreText)
	if r.text and not ignoreText then
		return r.text
	end
	if r.cash then
		return "$" .. Config.format(Config.rewardCash(r, player:GetAttribute("Income") or 0))
	end
	if r.strength then
		return "+" .. Config.format(Config.rewardStrength(r, player:GetAttribute("Strength") or 0)) .. " power"
	end
	if r.boost then
		return BOOST_NAME[r.boost] .. " x" .. tostring(r.mult)
	end
	return ""
end

------------------------------------------------------------------ buttons
local function sideButton(icon, text, color, x, y, right)
	local btn = new("TextButton", { Text = "", Size = UDim2.fromOffset(96, 96), AnchorPoint = Vector2.new(right and 1 or 0, 0.5), Position = right and UDim2.new(1, -x, 0.5, y) or UDim2.new(0, x, 0.5, y), BackgroundColor3 = Color3.fromRGB(44, 44, 54), AutoButtonColor = true, Parent = gui }, { corner(20), stroke(4) })
	new("Frame", { Size = UDim2.new(1, -12, 1, -12), Position = UDim2.fromOffset(6, 6), BackgroundColor3 = color, Parent = btn }, { corner(16), new("UIGradient", { Rotation = 90, Color = ColorSequence.new(WHITE, Color3.fromRGB(170, 170, 170)) }) })
	label({ Text = icon, Size = UDim2.new(1, -20, 1, -34), Position = UDim2.fromOffset(10, 6), StrokeT = 0, ZIndex = 2, Parent = btn })
	local name = label({ Text = text, Font = TITLE, Size = UDim2.new(1.3, 0, 0, 34), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 1, -30), StrokeT = 3, ZIndex = 3, Parent = btn })
	local dot = new("Frame", { Size = UDim2.fromOffset(30, 30), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -6, 0, 6), BackgroundColor3 = Color3.fromRGB(240, 40, 50), Visible = false, ZIndex = 4, Parent = btn }, { corner(15), stroke(3) })
	label({ Text = "!", Font = TITLE, Size = UDim2.fromScale(1, 1), StrokeT = 0, ZIndex = 5, Parent = dot })
	return btn, dot, name
end

local giftBtn, giftDot = sideButton("🎁", "Gifts", Color3.fromRGB(255, 120, 200), 18, -180)
giftBtn.Name = "GiftsBtn"
local giftTimer = new("Frame", { Size = UDim2.fromOffset(64, 24), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0, 2), BackgroundColor3 = Color3.fromRGB(30, 30, 40), ZIndex = 4, Parent = giftBtn }, { corner(12), stroke(2) })
local giftTimerText = label({ Text = "", Size = UDim2.new(1, -8, 1, -4), Position = UDim2.fromOffset(4, 2), StrokeT = 0, ZIndex = 5, Parent = giftTimer })
local dailyBtn, dailyDot = sideButton("🗓️", "Daily", Color3.fromRGB(90, 210, 255), 18, 180)
dailyBtn.Name = "DailyBtn"
local codeBtn, codeDot = sideButton("🎟️", "Codes", Color3.fromRGB(170, 120, 255), 150, -180)
codeBtn.Name = "CodesBtn"
local rebirthBtn, rebirthDot = sideButton("🔄", "Rebirth", Color3.fromRGB(255, 220, 70), 150, -60)
rebirthBtn.Name = "RebirthBtn"

------------------------------------------------------------------ panels
local panels = {}
local function panel(name, title, color, h)
	local f = new("Frame", { Name = name, Size = UDim2.fromOffset(560, h or 420), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), BackgroundColor3 = Color3.fromRGB(36, 34, 56), Visible = false, ZIndex = 10, Parent = gui }, { corner(22), stroke(5) })
	local head = new("Frame", { Size = UDim2.new(1, 0, 0, 64), BackgroundColor3 = color, ZIndex = 10, Parent = f }, { corner(22), new("UIGradient", { Rotation = 90, Color = ColorSequence.new(WHITE, Color3.fromRGB(190, 190, 190)) }) })
	label({ Text = title, Font = TITLE, Size = UDim2.new(1, -120, 0, 48), Position = UDim2.fromOffset(20, 8), StrokeT = 4, ZIndex = 11, Parent = head })
	local x = button({ Text = "X", Size = UDim2.fromOffset(52, 52), AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 14, 0, -14), ZIndex = 12, Parent = f }, Color3.fromRGB(235, 50, 60))
	x.MouseButton1Click:Connect(function()
		f.Visible = false
	end)
	panels[name] = f
	fitPanel(f)
	return f
end
local function open(f)
	for _, p in pairs(panels) do
		p.Visible = p == f and not f.Visible
	end
	-- the main shop / index panels share the screen: close them
	local main = player.PlayerGui:FindFirstChild("KickZooUI")
	if main and f.Visible then
		for _, p in ipairs(main:GetDescendants()) do
			if p:IsA("GuiObject") and p.Name:sub(-5) == "Panel" then
				p.Visible = false
			end
		end
	end
	if f.Visible then
		play("click")
		local sc = f:FindFirstChild("Fit")
		if sc then
			local target = sc.Scale
			sc.Scale = target * 0.6
			TweenService:Create(sc, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = target }):Play()
		end
	end
end

-------------------------------------------------- daily reward (7 day streak)
local dailyPanel = panel("DailyPanel", "DAILY REWARDS", Color3.fromRGB(60, 170, 255), 400)
label({ Text = "Come back every day! Miss a day and you start over.", Size = UDim2.new(1, -40, 0, 26), Position = UDim2.fromOffset(20, 74), StrokeT = 1, TextColor3 = Color3.fromRGB(200, 210, 240), ZIndex = 11, Parent = dailyPanel })
local dayTiles = {}
for i, r in ipairs(Config.DAILY) do
	local big = r.big
	local w = big and 150 or 112
	local x = big and 390 or 20 + ((i - 1) % 3) * 122
	local y = big and 110 or 110 + math.floor((i - 1) / 3) * 106
	local tile = new("Frame", { Size = UDim2.fromOffset(w, big and 206 or 96), Position = UDim2.fromOffset(x, y), BackgroundColor3 = Color3.fromRGB(70, 66, 100), ZIndex = 11, Parent = dailyPanel }, { corner(14), stroke(3) })
	label({ Text = "DAY " .. i, Font = TITLE, Size = UDim2.new(1, -8, 0, 22), Position = UDim2.fromOffset(4, 4), StrokeT = 2, ZIndex = 12, Parent = tile })
	label({ Text = r.icon, Size = UDim2.new(1, 0, 0, big and 90 or 36), Position = UDim2.fromOffset(0, 28), StrokeT = 0, ZIndex = 12, Parent = tile })
	label({ Text = r.text, Size = UDim2.new(1, -8, 0, big and 60 or 26), Position = UDim2.new(0, 4, 1, big and -66 or -30), StrokeT = 1, ZIndex = 12, TextWrapped = true, Parent = tile })
	dayTiles[i] = tile
end
local dailyClaim = button({ Name = "ClaimDaily", Text = "CLAIM!", Size = UDim2.fromOffset(240, 60), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -16), ZIndex = 12, Parent = dailyPanel }, GREEN)

local function today()
	return math.floor(os.time() / 86400)
end
local function dailyState()
	local last, streak = player:GetAttribute("DailyLast") or 0, player:GetAttribute("DailyStreak") or 0
	local d = today()
	local ready = last < d
	local nextDay = ready and ((last == d - 1 and streak < #Config.DAILY) and streak + 1 or 1) or streak
	return ready, nextDay
end
local function refreshDaily()
	local ready, nextDay = dailyState()
	for i, tile in ipairs(dayTiles) do
		local done = (not ready and i <= nextDay) or (ready and i < nextDay)
		tile.BackgroundColor3 = done and Color3.fromRGB(60, 150, 80) or (i == nextDay and Color3.fromRGB(255, 170, 40) or Color3.fromRGB(70, 66, 100))
	end
	dailyDot.Visible = ready
	local left = (today() + 1) * 86400 - os.time()
	dailyClaim.Text = ready and "CLAIM DAY " .. nextDay .. "!" or string.format("NEXT: %dh %dm", math.floor(left / 3600), math.floor(left % 3600 / 60))
	dailyClaim.BackgroundColor3 = ready and GREEN or Color3.fromRGB(120, 120, 130)
end
dailyBtn.MouseButton1Click:Connect(function()
	refreshDaily()
	open(dailyPanel)
end)
dailyClaim.MouseButton1Click:Connect(function()
	local ok, got = ExtrasFn:InvokeServer("daily")
	if ok then
		showGot(got)
		task.wait(0.2)
		refreshDaily()
		task.delay(1.2, function()
			dailyPanel.Visible = false
		end)
	end
end)

-------------------------------------------------------- play-time gifts
local giftPanel = panel("GiftsPanel", "FREE GIFTS", Color3.fromRGB(255, 110, 190), 380)
label({ Text = "Keep playing to open more gifts!", Size = UDim2.new(1, -40, 0, 26), Position = UDim2.fromOffset(20, 74), StrokeT = 1, TextColor3 = Color3.fromRGB(200, 210, 240), ZIndex = 11, Parent = giftPanel })
local giftTiles = {}
for i, g in ipairs(Config.GIFTS) do
	local tile = new("TextButton", { Name = "Gift" .. i, Text = "", Size = UDim2.fromOffset(120, 124), Position = UDim2.fromOffset(20 + ((i - 1) % 4) * 132, 110 + math.floor((i - 1) / 4) * 134), BackgroundColor3 = Color3.fromRGB(70, 66, 100), AutoButtonColor = true, ZIndex = 11, Parent = giftPanel }, { corner(14), stroke(3) })
	label({ Text = g.icon, Size = UDim2.new(1, 0, 0, 46), Position = UDim2.fromOffset(0, 8), StrokeT = 0, ZIndex = 12, Parent = tile })
	local name = label({ Text = g.text, Size = UDim2.new(1, -8, 0, 24), Position = UDim2.fromOffset(4, 56), StrokeT = 1, ZIndex = 12, Parent = tile })
	local timer = label({ Text = "", Font = TITLE, Size = UDim2.new(1, -8, 0, 30), Position = UDim2.fromOffset(4, 86), StrokeT = 2, ZIndex = 12, Parent = tile })
	giftTiles[i] = { tile = tile, timer = timer, name = name }
	tile.MouseButton1Click:Connect(function()
		local ok, got = ExtrasFn:InvokeServer("gift", i)
		if ok then
			showGot(got)
		else
			local x0 = tile.Position
			for k = 1, 4 do
				tile.Position = x0 + UDim2.fromOffset(k % 2 == 0 and -6 or 6, 0)
				task.wait(0.04)
			end
			tile.Position = x0
		end
	end)
end
giftBtn.MouseButton1Click:Connect(function()
	open(giftPanel)
end)
local function mmss(s)
	s = math.max(0, math.floor(s))
	return string.format("%d:%02d", math.floor(s / 60), s % 60)
end

-------------------------------------------------------------------- codes
local codePanel = panel("CodesPanel", "CODES", Color3.fromRGB(160, 110, 255), 260)
local box = new("TextBox", { Name = "CodeBox", Text = "", PlaceholderText = "Type a code...", Font = TITLE, TextScaled = true, TextColor3 = Color3.fromRGB(40, 40, 50), PlaceholderColor3 = Color3.fromRGB(150, 150, 160), ClearTextOnFocus = false, Size = UDim2.new(1, -60, 0, 60), Position = UDim2.fromOffset(30, 84), BackgroundColor3 = WHITE, ZIndex = 11, Parent = codePanel }, { corner(14), stroke(3), new("UIPadding", { PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 8), PaddingLeft = UDim.new(0, 12) }) })
local codeMsg = label({ Text = "Find codes in the game's description!", Size = UDim2.new(1, -60, 0, 24), Position = UDim2.fromOffset(30, 150), StrokeT = 1, TextColor3 = Color3.fromRGB(200, 210, 240), ZIndex = 11, Parent = codePanel })
local redeem = button({ Name = "Redeem", Text = "REDEEM", Size = UDim2.fromOffset(200, 54), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -14), ZIndex = 12, Parent = codePanel }, GREEN)
codeBtn.MouseButton1Click:Connect(function()
	open(codePanel)
end)
redeem.MouseButton1Click:Connect(function()
	local ok, got, text = ExtrasFn:InvokeServer("code", box.Text)
	if ok then
		codeMsg.Text = "✅ " .. tostring(text)
		codeMsg.TextColor3 = GREEN
		showGot(got)
		box.Text = ""
	else
		codeMsg.Text = "❌ " .. tostring(got or "Wrong code")
		codeMsg.TextColor3 = Color3.fromRGB(255, 90, 90)
	end
end)

------------------------------------------------------------------ rebirth
local rbPanel = panel("RebirthPanel", "REBIRTH", Color3.fromRGB(255, 200, 50), 380)
local rbNow = label({ Text = "", Font = TITLE, Size = UDim2.new(1, -40, 0, 40), Position = UDim2.fromOffset(20, 76), StrokeT = 3, TextColor3 = Color3.fromRGB(255, 220, 70), ZIndex = 11, Parent = rbPanel })
local rbGain = label({ Text = "", Size = UDim2.new(1, -40, 0, 64), Position = UDim2.fromOffset(20, 124), StrokeT = 2, TextColor3 = GREEN, TextWrapped = true, ZIndex = 11, Parent = rbPanel })
label({ Text = "You lose: your money and strength.\nYou keep: all your animals, giants, balls and upgrades.", Size = UDim2.new(1, -40, 0, 56), Position = UDim2.fromOffset(20, 194), StrokeT = 1, TextColor3 = Color3.fromRGB(255, 170, 170), TextWrapped = true, ZIndex = 11, Parent = rbPanel })
local rbBar = new("Frame", { Size = UDim2.new(1, -60, 0, 26), Position = UDim2.fromOffset(30, 258), BackgroundColor3 = Color3.fromRGB(20, 20, 30), ZIndex = 11, Parent = rbPanel }, { corner(13), stroke(2) })
local rbFill = new("Frame", { Size = UDim2.fromScale(0, 1), BackgroundColor3 = Color3.fromRGB(255, 200, 50), ZIndex = 12, Parent = rbBar }, { corner(13) })
local rbBarText = label({ Text = "", Size = UDim2.new(1, -10, 1, -4), Position = UDim2.fromOffset(5, 2), StrokeT = 2, ZIndex = 13, Parent = rbBar })
local rbGo = button({ Name = "DoRebirth", Text = "REBIRTH!", Size = UDim2.fromOffset(240, 56), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -14), ZIndex = 12, Parent = rbPanel }, Color3.fromRGB(255, 170, 30))
local function refreshRebirth()
	local n = player:GetAttribute("Rebirths") or 0
	local cost = player:GetAttribute("RebirthCost") or Config.rebirthCost(n)
	local money = player:GetAttribute("Money") or 0
	rbNow.Text = "Rebirths: " .. n .. "   (money x" .. string.format("%.1f", Config.rebirthIncome(n)) .. ")"
	rbGain.Text = string.format("Next rebirth: money x%.1f and kicks x%.1f forever!", Config.rebirthIncome(n + 1), Config.rebirthPower(n + 1))
	rbFill.Size = UDim2.fromScale(math.clamp(money / cost, 0, 1), 1)
	rbBarText.Text = "$" .. Config.format(money) .. " / $" .. Config.format(cost)
	local can = money >= cost
	rbGo.BackgroundColor3 = can and Color3.fromRGB(255, 170, 30) or Color3.fromRGB(120, 120, 130)
	rebirthDot.Visible = can
end
rebirthBtn.MouseButton1Click:Connect(function()
	refreshRebirth()
	open(rbPanel)
end)
rbGo.MouseButton1Click:Connect(function()
	local ok = ExtrasFn:InvokeServer("rebirth")
	if not ok then
		pop("NOT ENOUGH MONEY!", Color3.fromRGB(255, 90, 90), 120)
	end
	if ok then
		play("rebirth")
		rbPanel.Visible = false
		pop("REBIRTH " .. (player:GetAttribute("Rebirths") or 0) .. "!", Color3.fromRGB(255, 210, 50), -60)
		pop("MONEY x" .. string.format("%.1f", Config.rebirthIncome(player:GetAttribute("Rebirths") or 0)), GREEN, 10)
	end
end)

-------------------------------------------------- quest tracker (top right)
local quest = new("Frame", { Name = "QuestChip", Size = UDim2.fromOffset(220, 100), AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -16, 0, 204), BackgroundColor3 = BLACK, BackgroundTransparency = 0.45, Parent = gui }, { corner(16) })
label({ Text = "📜 QUEST", Font = TITLE, Size = UDim2.new(1, -20, 0, 22), Position = UDim2.fromOffset(10, 6), TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = Color3.fromRGB(255, 220, 70), Parent = quest })
local qText = label({ Text = "", Size = UDim2.new(1, -20, 0, 20), Position = UDim2.fromOffset(10, 30), TextXAlignment = Enum.TextXAlignment.Left, StrokeT = 1, Parent = quest })
local qBar = new("Frame", { Size = UDim2.new(1, -20, 0, 22), Position = UDim2.fromOffset(10, 62), BackgroundColor3 = Color3.fromRGB(20, 20, 30), Parent = quest }, { corner(11), stroke(2) })
local qFill = new("Frame", { Size = UDim2.fromScale(0, 1), BackgroundColor3 = Color3.fromRGB(80, 200, 255), Parent = qBar }, { corner(11) })
local qNum = label({ Text = "", Size = UDim2.new(1, -8, 1, -4), Position = UDim2.fromOffset(4, 2), StrokeT = 2, ZIndex = 2, Parent = qBar })
local qClaim = button({ Name = "ClaimQuest", Text = "CLAIM!", Size = UDim2.new(1, -20, 0, 44), Position = UDim2.fromOffset(10, 52), Visible = false, ZIndex = 3, Parent = quest }, GREEN)
local function refreshQuest()
	local i, n = player:GetAttribute("QuestI") or 1, player:GetAttribute("QuestN") or 0
	local q = Config.quest(i)
	qText.Text = q.text .. "  →  " .. rewardText(q, true)
	qFill.Size = UDim2.fromScale(math.clamp(n / q.goal, 0, 1), 1)
	qNum.Text = (q.kind == "dist" and (Config.format(n) .. " / " .. Config.format(q.goal) .. " m")) or (n .. " / " .. q.goal)
	qClaim.Visible = n >= q.goal
end
qClaim.MouseButton1Click:Connect(function()
	local ok, got = ExtrasFn:InvokeServer("quest")
	if ok then
		showGot(got)
	end
end)
player:GetAttributeChangedSignal("QuestI"):Connect(refreshQuest)
player:GetAttributeChangedSignal("QuestN"):Connect(refreshQuest)
do
	local lastQ = 0
	player:GetAttributeChangedSignal("Income"):Connect(function()
		if os.clock() - lastQ > 5 then
			lastQ = os.clock()
			refreshQuest()
		end
	end)
	-- the CLAIM button gently pulses so kids notice it
	local qs = new("UIScale", { Parent = qClaim })
	task.spawn(function()
		while true do
			if qClaim.Visible then
				TweenService:Create(qs, TweenInfo.new(0.4, Enum.EasingStyle.Sine), { Scale = 1.08 }):Play()
				task.wait(0.4)
				TweenService:Create(qs, TweenInfo.new(0.4, Enum.EasingStyle.Sine), { Scale = 1 }):Play()
			end
			task.wait(0.4)
		end
	end)
end

---------------------------------------------------- friends bonus chip
local friendChip = label({ Text = "", Size = UDim2.fromOffset(240, 20), AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 190, 1, -10), TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = Color3.fromRGB(255, 170, 230), StrokeT = 2, Parent = gui })
local function refreshFriends()
	local n = player:GetAttribute("Friends") or 0
	local rb = player:GetAttribute("Rebirths") or 0
	local parts = {}
	if n > 0 then
		table.insert(parts, "👫 Friends +" .. math.floor((Config.friendMult(n) - 1) * 100 + 0.5) .. "%")
	end
	if rb > 0 then
		table.insert(parts, "🔄 x" .. string.format("%.1f", Config.rebirthIncome(rb)))
	end
	friendChip.Text = table.concat(parts, "   ")
end
player:GetAttributeChangedSignal("Friends"):Connect(refreshFriends)
player:GetAttributeChangedSignal("Rebirths"):Connect(refreshFriends)

-- rebirth shout-out for the whole server
AnnounceFx.OnClientEvent:Connect(function(who, what, n)
	if what ~= "__rebirth" then
		return
	end
	local l = label({ Text = string.upper(who) .. " REBIRTHED! (" .. tostring(n) .. ")", Font = TITLE, Size = UDim2.fromOffset(600, 50), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 120), TextColor3 = Color3.fromRGB(255, 210, 50), StrokeT = 4, Parent = gui })
	task.delay(4, function()
		l:Destroy()
	end)
end)

--------------------------------------------------------------- ticking
task.spawn(function()
	task.wait(2)
	refreshQuest()
	refreshFriends()
	refreshDaily()
	-- first visit of the day: show the daily reward right away
	if dailyState() then
		task.wait(4)
		if not dailyPanel.Visible then
			open(dailyPanel)
		end
	end
end)

local lastDay = today()
task.spawn(function()
	while true do
		local joined = player:GetAttribute("JoinedAt")
		local played = joined and (workspace:GetServerTimeNow() - joined) or 0
		local ready, nextWait = 0, nil
		for i, g in ipairs(Config.GIFTS) do
			local t = giftTiles[i]
			local taken = player:GetAttribute("Gift" .. i)
			local left = g.mins * 60 - played
			if taken then
				t.timer.Text = "✅"
				t.tile.BackgroundColor3 = Color3.fromRGB(60, 120, 70)
			elseif left <= 0 then
				t.timer.Text = "OPEN!"
				t.timer.TextColor3 = GREEN
				t.tile.BackgroundColor3 = Color3.fromRGB(255, 160, 40)
				ready = ready + 1
			else
				t.timer.Text = mmss(left)
				t.timer.TextColor3 = WHITE
				t.tile.BackgroundColor3 = Color3.fromRGB(70, 66, 100)
				nextWait = nextWait or left
			end
		end
		giftDot.Visible = ready > 0
		giftTimer.Visible = ready == 0 and nextWait ~= nil
		giftTimerText.Text = nextWait and mmss(nextWait) or ""
		refreshRebirth()
		if today() ~= lastDay or os.time() % 60 == 0 then
			lastDay = today()
			refreshDaily()
		end
		task.wait(1)
	end
end)

codeDot.Visible = false
