-- Kick Zoo client: power meter, KICK button, ball flight, camera, animals, menus.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local HttpService = game:GetService("HttpService")
local TweenService = game:GetService("TweenService")

local player = Players.LocalPlayer
local Shared = ReplicatedStorage:WaitForChild("KickZoo")
local Config = require(Shared:WaitForChild("Config"))
local ModelData = require(Shared:WaitForChild("ModelData"))
local BlockRig = require(Shared:WaitForChild("BlockRig"))
local AvatarAnim = require(Shared:WaitForChild("AvatarAnim"))
local Remotes = Shared:WaitForChild("Remotes")
local KickFn = Remotes:WaitForChild("Kick")
local BuyFn = Remotes:WaitForChild("Buy")
local KickFx = Remotes:WaitForChild("KickFx")

local camera = workspace.CurrentCamera
local fx = Instance.new("Folder")
fx.Name = "KickZooFx"
fx.Parent = workspace

---------------------------------------------------------------- ui helpers
local FONT = Enum.Font.FredokaOne
local INK = Color3.fromRGB(27, 42, 74)
local WHITE = Color3.new(1, 1, 1)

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
	return new("UIStroke", { Thickness = t or 3, Color = color or INK, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual })
end

local function label(props)
	local strokeT = props.StrokeT or 2
	props.StrokeT = nil
	props.BackgroundTransparency = 1
	props.Font = props.Font or FONT
	props.TextColor3 = props.TextColor3 or WHITE
	props.TextScaled = props.TextScaled ~= false
	return new("TextLabel", props, { stroke(strokeT) })
end

local gui = new("ScreenGui", { Name = "KickZooUI", ResetOnSpawn = false, IgnoreGuiInset = false, Parent = player:WaitForChild("PlayerGui") })

-- money chip
local moneyChip = new("Frame", { Size = UDim2.fromOffset(190, 64), Position = UDim2.fromOffset(16, 12), BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 0.45, Parent = gui }, { corner(16) })
local moneyLabel = label({ Text = "$0", Size = UDim2.new(1, -20, 0, 38), Position = UDim2.fromOffset(10, 2), TextColor3 = Color3.fromRGB(125, 255, 138), TextXAlignment = Enum.TextXAlignment.Left, Parent = moneyChip })
local rateLabel = label({ Text = "+$0/s", Size = UDim2.new(1, -20, 0, 20), Position = UDim2.fromOffset(10, 40), TextXAlignment = Enum.TextXAlignment.Left, StrokeT = 1, Parent = moneyChip })

-- distance chip (visible while the ball flies)
local distChip = new("Frame", { Size = UDim2.fromOffset(170, 64), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 12), BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 0.45, Visible = false, Parent = gui }, { corner(16) })
local distLabel = label({ Text = "0 m", Size = UDim2.new(1, -16, 0, 40), Position = UDim2.fromOffset(8, 2), Parent = distChip })
local zoneLabel = label({ Text = "Meadow", Size = UDim2.new(1, -16, 0, 18), Position = UDim2.fromOffset(8, 42), StrokeT = 1, Parent = distChip })

-- power meter
local meter = new("Frame", { Size = UDim2.new(0, 38, 0.42, 0), Position = UDim2.new(0, 24, 0.17, 0), BackgroundColor3 = WHITE, Parent = gui }, {
	corner(19), stroke(3, WHITE),
	new("UIGradient", { Rotation = -90, Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, Color3.fromRGB(232, 51, 59)),
		ColorSequenceKeypoint.new(0.45, Color3.fromRGB(255, 155, 41)),
		ColorSequenceKeypoint.new(0.78, Color3.fromRGB(255, 225, 74)),
		ColorSequenceKeypoint.new(0.88, Color3.fromRGB(68, 209, 107)),
		ColorSequenceKeypoint.new(1, Color3.fromRGB(68, 209, 107)),
	}) }),
})
new("Frame", { Size = UDim2.new(1, 6, 1 - Config.PERFECT_AT, 0), Position = UDim2.fromOffset(-3, 0), BackgroundTransparency = 1, Parent = meter }, { corner(17), stroke(3, WHITE) })
local marker = new("Frame", { Size = UDim2.new(1.7, 0, 0, 9), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 1), BackgroundColor3 = WHITE, ZIndex = 3, Parent = meter }, { corner(5), stroke(2) })
label({ Text = "POWER", Size = UDim2.fromOffset(70, 20), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 1, 8), Parent = meter })

-- buttons
local bottom = new("Frame", { Size = UDim2.fromOffset(380, 84), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -18), BackgroundTransparency = 1, Parent = gui })
local kickBtn = new("TextButton", { Text = "KICK!", Font = FONT, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(220, 80), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), BackgroundColor3 = Color3.fromRGB(255, 107, 26), AutoButtonColor = true, Parent = bottom }, { corner(22), stroke(4), new("UIPadding", { PaddingTop = UDim.new(0, 10), PaddingBottom = UDim.new(0, 10) }) })
local zooBtn = new("TextButton", { Text = "ZOO", Font = FONT, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(70, 70), Position = UDim2.fromOffset(0, 6), BackgroundColor3 = Color3.fromRGB(35, 179, 90), Parent = bottom }, { corner(18), stroke(3), new("UIPadding", { PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8) }) })
local upBtn = new("TextButton", { Text = "UPGRADE", Font = FONT, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(70, 70), AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 0, 0, 6), BackgroundColor3 = Color3.fromRGB(47, 107, 255), Parent = bottom }, { corner(18), stroke(3), new("UIPadding", { PaddingLeft = UDim.new(0, 6), PaddingRight = UDim.new(0, 6) }) })
local zooDot = new("Frame", { Size = UDim2.fromOffset(18, 18), Position = UDim2.new(1, -10, 0, -8), BackgroundColor3 = Color3.fromRGB(255, 59, 59), Visible = false, Parent = zooBtn }, { corner(9), stroke(2, WHITE) })

local hint = label({ Text = "Press KICK when the marker is at the top!", Size = UDim2.fromOffset(420, 26), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -110), Parent = gui })
local message = label({ Text = "", Size = UDim2.fromOffset(460, 34), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.62), TextColor3 = Color3.fromRGB(255, 225, 74), Visible = false, Parent = gui })
local perfectLabel = label({ Text = "PERFECT!", Size = UDim2.fromOffset(300, 70), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.36), Rotation = -6, TextColor3 = Color3.fromRGB(255, 207, 51), StrokeT = 4, Visible = false, Parent = gui })

-- catch popup
local popup = new("Frame", { Size = UDim2.fromOffset(360, 150), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.12), BackgroundTransparency = 1, Visible = false, Parent = gui })
local oddsPill = new("TextLabel", { Size = UDim2.fromOffset(120, 32), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), BackgroundColor3 = Color3.fromRGB(255, 207, 51), Font = FONT, TextScaled = true, TextColor3 = Color3.fromRGB(58, 37, 0), Text = "1 in 3", Parent = popup }, { corner(16), new("UIPadding", { PaddingTop = UDim.new(0, 4), PaddingBottom = UDim.new(0, 4) }) })
local popName = label({ Text = "", Size = UDim2.new(1, 0, 0, 52), Position = UDim2.fromOffset(0, 36), StrokeT = 4, Parent = popup })
local popNew = label({ Text = "", Size = UDim2.new(1, 0, 0, 24), Position = UDim2.fromOffset(0, 90), TextColor3 = Color3.fromRGB(255, 207, 51), Parent = popup })
local popEarn = label({ Text = "", Size = UDim2.new(1, 0, 0, 26), Position = UDim2.fromOffset(0, 116), TextColor3 = Color3.fromRGB(125, 255, 138), Parent = popup })

-- panels
local function panel(title)
	local p = new("Frame", { Size = UDim2.fromScale(0.9, 0.78), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), BackgroundColor3 = Color3.fromRGB(31, 39, 71), Visible = false, ZIndex = 10, Parent = gui }, {
		corner(22), stroke(3, Color3.fromRGB(59, 70, 119)), new("UISizeConstraint", { MaxSize = Vector2.new(560, 620) }),
	})
	label({ Text = title, Size = UDim2.new(1, -90, 0, 40), Position = UDim2.fromOffset(18, 12), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 11, Parent = p })
	local close = new("TextButton", { Text = "X", Font = FONT, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(44, 44), AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -12, 0, 10), BackgroundColor3 = Color3.fromRGB(232, 51, 59), ZIndex = 11, Parent = p }, { corner(12), new("UIPadding", { PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 8) }) })
	local list = new("ScrollingFrame", { Size = UDim2.new(1, -24, 1, -76), Position = UDim2.fromOffset(12, 64), BackgroundTransparency = 1, BorderSizePixel = 0, ScrollBarThickness = 6, AutomaticCanvasSize = Enum.AutomaticSize.Y, CanvasSize = UDim2.new(), ZIndex = 11, Parent = p })
	close.Activated:Connect(function()
		p.Visible = false
	end)
	return p, list
end

local upPanel, upList = panel("Upgrades")
new("UIListLayout", { Padding = UDim.new(0, 10), Parent = upList })
local zooPanel, zooList = panel("My Zoo")
new("UIGridLayout", { CellSize = UDim2.fromOffset(150, 120), CellPadding = UDim2.fromOffset(10, 10), SortOrder = Enum.SortOrder.LayoutOrder, Parent = zooList })

---------------------------------------------------------------------- state
local function zoo()
	local raw = player:GetAttribute("Zoo")
	if not raw then
		return {}
	end
	local ok, t = pcall(HttpService.JSONDecode, HttpService, raw)
	return ok and t or {}
end

local function level(id)
	return player:GetAttribute("Up_" .. id) or 0
end

local function flash(obj, seconds)
	obj.Visible = true
	task.delay(seconds, function()
		obj.Visible = false
	end)
end

local function showMessage(text)
	message.Text = text
	flash(message, 2)
end

local function animalColor(id)
	local p = ModelData.animals[id].parts[1]
	return Color3.fromRGB(p.c[1], p.c[2], p.c[3])
end

local function renderUpgrades()
	for _, c in ipairs(upList:GetChildren()) do
		if c:IsA("Frame") then
			c:Destroy()
		end
	end
	local money = player:GetAttribute("Money") or 0
	for i, u in ipairs(Config.UPGRADES) do
		local l = level(u.id)
		local maxed = l >= u.max
		local cost = u.cost(l)
		local row = new("Frame", { Size = UDim2.new(1, -8, 0, 78), BackgroundColor3 = Color3.fromRGB(48, 58, 99), LayoutOrder = i, ZIndex = 12, Parent = upList }, { corner(16) })
		label({ Text = u.name .. "  (level " .. l .. ")", Size = UDim2.new(1, -150, 0, 30), Position = UDim2.fromOffset(14, 10), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 13, Parent = row })
		label({ Text = u.desc(l), Size = UDim2.new(1, -150, 0, 22), Position = UDim2.fromOffset(14, 44), TextXAlignment = Enum.TextXAlignment.Left, StrokeT = 1, TextColor3 = Color3.fromRGB(200, 210, 240), ZIndex = 13, Parent = row })
		local can = (not maxed) and money >= cost
		local buy = new("TextButton", { Text = maxed and "MAX" or ("$" .. Config.format(cost)), Font = FONT, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(120, 52), AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -12, 0.5, 0), BackgroundColor3 = can and Color3.fromRGB(68, 209, 107) or Color3.fromRGB(107, 115, 149), AutoButtonColor = can, ZIndex = 13, Parent = row }, { corner(12), new("UIPadding", { PaddingTop = UDim.new(0, 10), PaddingBottom = UDim.new(0, 10), PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8) }) })
		buy.Activated:Connect(function()
			if can then
				BuyFn:InvokeServer(u.id)
			end
		end)
	end
end

local function renderZoo()
	for _, c in ipairs(zooList:GetChildren()) do
		if c:IsA("Frame") then
			c:Destroy()
		end
	end
	local z = zoo()
	for i, a in ipairs(Config.ANIMALS) do
		local n = z[a.id] or 0
		local cell = new("Frame", { BackgroundColor3 = n > 0 and Color3.fromRGB(48, 58, 99) or Color3.fromRGB(38, 44, 78), LayoutOrder = i, ZIndex = 12, Parent = zooList }, { corner(16) })
		new("Frame", { Size = UDim2.fromOffset(40, 40), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 8), BackgroundColor3 = n > 0 and animalColor(a.id) or Color3.fromRGB(25, 30, 55), ZIndex = 13, Parent = cell }, { corner(10), stroke(2, WHITE) })
		label({ Text = n > 0 and (a.name .. " x" .. n) or "???", Size = UDim2.new(1, -10, 0, 24), Position = UDim2.fromOffset(5, 52), ZIndex = 13, Parent = cell })
		local zoneName = Config.zoneAt(0).name
		for _, zz in ipairs(Config.ZONES) do
			if zz.id == a.zone then
				zoneName = zz.name
			end
		end
		label({ Text = zoneName .. " - 1 in " .. a.odds, Size = UDim2.new(1, -10, 0, 16), Position = UDim2.fromOffset(5, 78), StrokeT = 1, TextColor3 = Color3.fromRGB(200, 210, 240), ZIndex = 13, Parent = cell })
		label({ Text = "+$" .. Config.format(a.income) .. "/s", Size = UDim2.new(1, -10, 0, 16), Position = UDim2.fromOffset(5, 97), StrokeT = 1, TextColor3 = Color3.fromRGB(125, 255, 138), ZIndex = 13, Parent = cell })
	end
end

upBtn.Activated:Connect(function()
	zooPanel.Visible = false
	upPanel.Visible = not upPanel.Visible
	renderUpgrades()
end)
zooBtn.Activated:Connect(function()
	upPanel.Visible = false
	zooPanel.Visible = not zooPanel.Visible
	zooDot.Visible = false
	renderZoo()
end)

------------------------------------------------------------------- the ball
local PHI = (1 + math.sqrt(5)) / 2
local PATCH_DIRS = {
	Vector3.new(0, 1, PHI), Vector3.new(0, -1, PHI), Vector3.new(0, 1, -PHI), Vector3.new(0, -1, -PHI),
	Vector3.new(1, PHI, 0), Vector3.new(-1, PHI, 0), Vector3.new(1, -PHI, 0), Vector3.new(-1, -PHI, 0),
	Vector3.new(PHI, 0, 1), Vector3.new(-PHI, 0, 1), Vector3.new(PHI, 0, -1), Vector3.new(-PHI, 0, -1),
}

local function makeBall()
	local model = new("Model", { Name = "KickBall", Parent = fx })
	local parts, offsets = {}, {}
	local main = new("Part", { Shape = Enum.PartType.Ball, Size = Vector3.new(2, 2, 2), Color = WHITE, Material = Enum.Material.SmoothPlastic, Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, Parent = model })
	table.insert(parts, main)
	table.insert(offsets, CFrame.new())
	for _, d in ipairs(PATCH_DIRS) do
		local dir = d.Unit
		local patch = new("Part", { Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.1, 0.62, 0.62), Color = Color3.fromRGB(21, 21, 21), Material = Enum.Material.SmoothPlastic, Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false, Parent = model })
		table.insert(parts, patch)
		table.insert(offsets, CFrame.lookAt(dir * 0.96, dir * 2) * CFrame.Angles(0, math.pi / 2, 0))
	end
	local ball = { model = model, parts = parts, offsets = offsets, cfs = {} }
	function ball:place(cf)
		for i = 1, #self.parts do
			self.cfs[i] = cf * self.offsets[i]
		end
		workspace:BulkMoveTo(self.parts, self.cfs, Enum.BulkMoveMode.FireCFrameChanged)
	end
	function ball:show(on)
		for _, p in ipairs(self.parts) do
			p.Transparency = on and 0 or 1
		end
	end
	return ball
end

local myBall = makeBall()

local function groundUnder(char)
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	if not (hrp and hum) then
		return nil
	end
	return hrp, hum, hrp.Position.Y - hum.HipHeight - hrp.Size.Y / 2
end

local function footBallCF(char)
	local hrp, _, gy = groundUnder(char)
	if not hrp then
		return nil
	end
	local p = hrp.CFrame * CFrame.new(0.7, 0, -2.4)
	return CFrame.new(p.Position.X, gy + 1, p.Position.Z)
end

-------------------------------------------------------------------- my zoo
local pen = {}
local penFolder = new("Folder", { Name = "MyZoo", Parent = fx })
local function buildPenFence()
	local c = Color3.new(1, 1, 1)
	local function rail(size, pos)
		new("Part", { Size = size, Position = pos, Color = c, Anchored = true, Material = Enum.Material.SmoothPlastic, Parent = penFolder })
	end
	rail(Vector3.new(24, 1.2, 0.6), Vector3.new(29, 1.4, 8))
	rail(Vector3.new(24, 1.2, 0.6), Vector3.new(29, 1.4, 44))
	rail(Vector3.new(0.6, 1.2, 36), Vector3.new(41, 1.4, 26))
	local sign = new("Part", { Size = Vector3.new(10, 3, 0.4), Position = Vector3.new(29, 4, 8), Color = Color3.fromRGB(35, 179, 90), Anchored = true, Parent = penFolder })
	local sg = new("SurfaceGui", { Face = Enum.NormalId.Back, Parent = sign })
	label({ Text = "MY ZOO", Size = UDim2.fromScale(1, 1), Parent = sg })
end
buildPenFence()

local function refreshPen()
	local z = zoo()
	local i = 0
	for _, a in ipairs(Config.ANIMALS) do
		local n = z[a.id] or 0
		if n > 0 then
			local entry = pen[a.id]
			if not entry then
				local rig = BlockRig.new(ModelData.animals[a.id], penFolder, a.id)
				rig:play("Idle")
				local bb = new("BillboardGui", { Size = UDim2.fromOffset(140, 30), StudsOffsetWorldSpace = Vector3.new(0, 7, 0), AlwaysOnTop = false, MaxDistance = 120, Adornee = rig.parts[1], Parent = rig.model })
				entry = { rig = rig, text = label({ Text = "", Size = UDim2.fromScale(1, 1), Parent = bb }) }
				pen[a.id] = entry
			end
			local col, row = i % 2, math.floor(i / 2)
			entry.rig:setCFrame(CFrame.new(23 + col * 11, 0, 13 + row * 7) * CFrame.Angles(0, math.pi / 2, 0))
			entry.text.Text = a.name .. " x" .. n
			i = i + 1
		end
	end
end

----------------------------------------------------------------- flights
local flights = {}
local camMode = "player"    -- player | follow | return
local camTarget = nil
local camReturnT = 0

local function spawnAnimal(id, pos, lifetime)
	local rig = BlockRig.new(ModelData.animals[id], fx, id)
	local base = CFrame.new(pos) * CFrame.Angles(0, math.pi, 0)  -- face back towards the kick line
	rig:play("Happy", { loop = false, fade = 0 })
	local t0 = os.clock()
	local conn
	conn = RunService.RenderStepped:Connect(function()
		local k = math.min(1, (os.clock() - t0) / 0.3)
		rig:setCFrame(base * CFrame.new(0, -4 * (1 - k) ^ 2, 0))
		if k >= 1 then
			conn:Disconnect()
		end
	end)
	task.delay(1.0, function()
		rig:play("Eat", { loop = false })
	end)
	task.delay(2.0, function()
		rig:play("Idle")
	end)
	task.delay(lifetime, function()
		rig:destroy()
	end)
	return rig
end

local function showPopup(result)
	local a = Config.ANIMAL_BY_ID[result.animal]
	oddsPill.Text = "1 in " .. result.odds
	popName.Text = a.name
	popNew.Text = result.isNew and "NEW ANIMAL!" or ("You have " .. (result.count or 1))
	popEarn.Text = "+$" .. Config.format(a.income) .. "/s"
	popup.Visible = true
end

-- start a ball flight for any kicker
local function launch(ball, startCF, result, mine)
	local land = Vector3.new(result.landX, 1, Config.KICK_LINE_Z - result.dist)
	local f = {
		ball = ball, mine = mine, result = result, t = 0, spin = 0,
		start = startCF.Position, land = land,
		dur = Config.flightTime(result.dist),
		h = 4 + result.dist * 0.22,
		speed = 1.5 + result.dist / 120,
	}
	table.insert(flights, f)
	if mine then
		camMode = "follow"
		camera.CameraType = Enum.CameraType.Scriptable
		distChip.Visible = true
	end
end

local function onLanded(f)
	local result = f.result
	local animalPos = Vector3.new(f.land.X, 0, f.land.Z - 3)
	if f.mine then
		spawnAnimal(result.animal, animalPos, 12)
		showPopup(result)
		if result.isNew then
			zooDot.Visible = true
			AvatarAnim.play(player.Character, "Cheer")
		end
		task.delay(0.7, function()
			f.ball:show(false)
		end)
		task.delay(2.7, function()
			popup.Visible = false
			camMode = "return"
			camReturnT = 0
		end)
	else
		spawnAnimal(result.animal, animalPos, 7)
		task.delay(0.7, function()
			f.ball.model:Destroy()
		end)
	end
end

------------------------------------------------------------------ kicking
local ready = true
local meterT, meterVal = 0, 0

local function inKickArea(pos)
	local a = Config.KICK_AREA
	return pos.Z >= a.minZ and pos.Z <= a.maxZ and math.abs(pos.X) <= a.halfX
end

local function finishKick()
	myBall:show(true)
	ready = true
	meterT = 0
	kickBtn.BackgroundColor3 = Color3.fromRGB(255, 107, 26)
	kickBtn.Text = "KICK!"
end

local function tryKick()
	if not ready or upPanel.Visible or zooPanel.Visible then
		return
	end
	local char = player.Character
	local hrp, hum = groundUnder(char)
	if not hrp or hum.Health <= 0 then
		return
	end
	if not inKickArea(hrp.Position) then
		showMessage("Go back to the kick line to kick!")
		return
	end
	ready = false
	hint.Visible = false
	kickBtn.BackgroundColor3 = Color3.fromRGB(138, 147, 184)
	kickBtn.Text = "..."
	local power = meterVal
	if power >= Config.PERFECT_AT then
		flash(perfectLabel, 0.8)
	end

	-- face down the field and stand still for the kick
	hrp.CFrame = CFrame.new(hrp.Position)
	hrp.AssemblyLinearVelocity = Vector3.new()
	local oldSpeed = hum.WalkSpeed
	local oldJump = hum.JumpPower
	hum.WalkSpeed = 0
	hum.JumpPower = 0
	AvatarAnim.play(char, "Kick")

	local result
	task.spawn(function()
		local ok, res = pcall(function()
			return KickFn:InvokeServer(power)
		end)
		result = (ok and res) or false
	end)

	task.spawn(function()
		task.wait(AvatarAnim.KICK_CONTACT)
		local startCF = footBallCF(char) or CFrame.new(hrp.Position)
		local t0 = os.clock()
		while result == nil and os.clock() - t0 < 6 do
			task.wait()
		end
		task.delay(0.5, function()
			if hum.Parent then
				hum.WalkSpeed = oldSpeed
				hum.JumpPower = oldJump
			end
		end)
		if not result then
			showMessage("Wait a moment and try again")
			finishKick()
			return
		end
		launch(myBall, startCF, result, true)
	end)
end

kickBtn.Activated:Connect(tryKick)
UserInputService.InputBegan:Connect(function(input, processed)
	if processed then
		return
	end
	if input.KeyCode == Enum.KeyCode.E or input.KeyCode == Enum.KeyCode.F or input.KeyCode == Enum.KeyCode.ButtonX then
		tryKick()
	end
end)

-- other players' kicks
KickFx.OnClientEvent:Connect(function(kicker, result)
	local char = kicker and kicker.Character
	if not char then
		return
	end
	AvatarAnim.play(char, "Kick")
	task.delay(AvatarAnim.KICK_CONTACT, function()
		local startCF = footBallCF(char) or CFrame.new(result.fromX, 1, result.fromZ)
		launch(makeBall(), startCF, result, false)
	end)
end)

---------------------------------------------------------------- attributes
local function refreshMoney()
	moneyLabel.Text = "$" .. Config.format(player:GetAttribute("Money") or 0)
	rateLabel.Text = "+$" .. Config.format(player:GetAttribute("Income") or 0) .. "/s"
	if upPanel.Visible then
		renderUpgrades()
	end
end
player:GetAttributeChangedSignal("Money"):Connect(refreshMoney)
player:GetAttributeChangedSignal("Income"):Connect(refreshMoney)
player:GetAttributeChangedSignal("Zoo"):Connect(function()
	refreshPen()
	if zooPanel.Visible then
		renderZoo()
	end
end)
refreshMoney()
refreshPen()

---------------------------------------------------------------------- loop
RunService.RenderStepped:Connect(function(dt)
	-- power meter
	if ready then
		meterT = meterT + dt * Config.meterSpeed(level("meter"))
		meterVal = 0.5 - 0.5 * math.cos(meterT * math.pi)
	end
	marker.Position = UDim2.fromScale(0.5, 1 - meterVal)

	-- my ball waits at my feet
	if ready then
		local cf = footBallCF(player.Character)
		if cf then
			myBall:place(cf)
		end
	end

	-- flights
	for i = #flights, 1, -1 do
		local f = flights[i]
		f.t = math.min(1, f.t + dt / f.dur)
		f.spin = f.spin + dt * f.speed
		local t = f.t
		local zt = 1 - (1 - t) ^ 1.6
		local pos = Vector3.new(
			f.start.X + (f.land.X - f.start.X) * zt,
			f.start.Y + (f.land.Y - f.start.Y) * t + f.h * 4 * t * (1 - t),
			f.start.Z + (f.land.Z - f.start.Z) * zt
		)
		f.ball:place(CFrame.new(pos) * AvatarAnim.ballSpin(f.spin))
		f.pos = pos
		if f.mine then
			camTarget = pos
			local d = math.max(0, Config.KICK_LINE_Z - pos.Z)
			distLabel.Text = math.floor(d) .. " m"
			zoneLabel.Text = Config.zoneAt(d).name
		end
		if t >= 1 then
			table.remove(flights, i)
			onLanded(f)
		end
	end

	-- camera
	if camMode == "follow" and camTarget then
		local want = CFrame.lookAt(camTarget + Vector3.new(-7, 7 + math.max(0, camTarget.Y) * 0.35, 18), camTarget + Vector3.new(0, 0, -10))
		camera.CFrame = camera.CFrame:Lerp(want, 1 - 0.002 ^ dt)
	elseif camMode == "return" then
		camReturnT = camReturnT + dt
		local hrp = groundUnder(player.Character)
		if hrp then
			local want = CFrame.lookAt(hrp.Position + Vector3.new(0, 8, 16), hrp.Position + Vector3.new(0, 2, -6))
			camera.CFrame = camera.CFrame:Lerp(want, 1 - 0.0005 ^ dt)
		end
		if camReturnT > 0.9 then
			camMode = "player"
			camera.CameraType = Enum.CameraType.Custom
			distChip.Visible = false
			finishKick()
		end
	end

	BlockRig.stepAll(dt)
end)

player.CharacterAdded:Connect(function()
	if camMode ~= "player" then
		camMode = "player"
		camera.CameraType = Enum.CameraType.Custom
	end
	distChip.Visible = false
	popup.Visible = false
	if not ready and #flights == 0 then
		finishKick()
	end
end)
