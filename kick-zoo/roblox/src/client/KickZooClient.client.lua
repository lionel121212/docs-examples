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
require(Shared:WaitForChild("EggPets")) -- adds the Mystery Egg animals to ModelData
local BlockRig = require(Shared:WaitForChild("BlockRig"))
local AvatarAnim = require(Shared:WaitForChild("AvatarAnim"))
local Remotes = Shared:WaitForChild("Remotes")
local KickFn = Remotes:WaitForChild("Kick")
local BuyFn = Remotes:WaitForChild("Buy")
local KickFx = Remotes:WaitForChild("KickFx")
local CarryFn = Remotes:WaitForChild("Carry")
local DropFn = Remotes:WaitForChild("Drop")
local AnnounceFx = Remotes:WaitForChild("Announce")
local LevelUpFx = Remotes:WaitForChild("TreadLevelUp")
local BallFn = Remotes:WaitForChild("Ball")
local AdminFn = Remotes:WaitForChild("Admin")
Remotes:WaitForChild("Guard")
local Lighting = game:GetService("Lighting")

local camera = workspace.CurrentCamera
-- players spawn on the plaza and claim a FREE base by walking into it.
-- Until then: a banner at the top and big bouncing arrows over every free base.
if not player:GetAttribute("Base") then
	local hint = Instance.new("ScreenGui")
	hint.Name = "ClaimHint"
	hint.ResetOnSpawn = false
	hint.IgnoreGuiInset = true
	hint.Parent = player:WaitForChild("PlayerGui")
	local banner = Instance.new("TextLabel")
	banner.Text = "WALK INTO A FREE BASE TO CLAIM IT!"
	banner.Font = Enum.Font.LuckiestGuy
	banner.TextScaled = true
	banner.TextColor3 = Color3.fromRGB(255, 214, 10)
	banner.BackgroundTransparency = 1
	banner.AnchorPoint = Vector2.new(0.5, 0)
	banner.Position = UDim2.fromScale(0.5, 0.1)
	banner.Size = UDim2.fromScale(0.6, 0.07)
	banner.Parent = hint
	local st = Instance.new("UIStroke")
	st.Thickness = 4
	st.Parent = banner
	local folder = workspace:WaitForChild("KickZooWorld"):WaitForChild("Bases")
	local marks = {}
	for i, b in ipairs(Config.BASES) do
		local a = Instance.new("Part")
		a.Anchored, a.CanCollide, a.CanQuery, a.CanTouch = true, false, false, false
		a.Transparency = 1
		a.Size = Vector3.new(1, 1, 1)
		a.Position = Config.basePos(i, Vector3.new(0, 10, Config.BASE_DEPTH / 2))
		a.Parent = workspace
		local bb = Instance.new("BillboardGui")
		bb.Size = UDim2.fromOffset(200, 130)
		bb.AlwaysOnTop = true
		bb.LightInfluence = 0
		bb.Adornee = a
		bb.Parent = hint
		local t = Instance.new("TextLabel")
		t.Text = "FREE BASE\n▼"
		t.Font = Enum.Font.LuckiestGuy
		t.TextScaled = true
		t.TextColor3 = b.color:Lerp(Color3.new(1, 1, 1), 0.35)
		t.BackgroundTransparency = 1
		t.Size = UDim2.fromScale(1, 1)
		t.Parent = bb
		local s2 = Instance.new("UIStroke")
		s2.Thickness = 4
		s2.Parent = t
		marks[i] = { part = a, gui = bb, y = a.Position.Y }
	end
	local con = game:GetService("RunService").RenderStepped:Connect(function()
		local k = math.abs(math.sin(os.clock() * 4)) * 3
		for i, m in pairs(marks) do
			m.gui.Enabled = not folder:GetAttribute("Taken" .. i)
			m.part.Position = Vector3.new(m.part.Position.X, m.y + k, m.part.Position.Z)
		end
	end)
	while not player:GetAttribute("Base") do
		player:GetAttributeChangedSignal("Base"):Wait()
	end
	con:Disconnect()
	for _, m in pairs(marks) do
		m.part:Destroy()
	end
	hint:Destroy()
end
local myBase = player:GetAttribute("Base")
local function atBase(offset)
	return Config.basePos(myBase, offset)
end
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
-- stats, bottom left: big icon + big number
local TITLE = Enum.Font.LuckiestGuy
local function statRow(icon, color, y)
	local row = new("Frame", { Size = UDim2.fromOffset(240, 52), AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 18, 1, y), BackgroundTransparency = 1, Parent = gui })
	label({ Text = icon, Size = UDim2.fromOffset(48, 48), Position = UDim2.fromOffset(0, 2), StrokeT = 0, Parent = row })
	return label({ Text = "0", Font = TITLE, Size = UDim2.new(1, -58, 0, 44), Position = UDim2.fromOffset(56, 4), TextColor3 = color, TextXAlignment = Enum.TextXAlignment.Left, StrokeT = 3, Parent = row })
end
local strLabel = statRow("💪", Color3.fromRGB(80, 200, 255), -86)
local moneyLabel = statRow("💵", Color3.fromRGB(125, 255, 110), -30)
local rateLabel = label({ Text = "+$0/s", Size = UDim2.fromOffset(200, 20), AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 76, 1, -10), TextXAlignment = Enum.TextXAlignment.Left, StrokeT = 2, Parent = gui })




local strGain = label({ Text = "", Size = UDim2.fromOffset(200, 36), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.42), TextColor3 = Color3.fromRGB(255, 170, 60), Visible = false, Parent = gui })

-- what you carry (top right)
local carryChip = new("Frame", { Size = UDim2.fromOffset(220, 92), AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -16, 0, 100), BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 0.45, Parent = gui }, { corner(16) })
local carryLabel = label({ Text = "Carrying 0/3", Size = UDim2.new(1, -20, 0, 26), Position = UDim2.fromOffset(10, 6), TextXAlignment = Enum.TextXAlignment.Left, Parent = carryChip })
local powerLabel = label({ Text = "Kick power x1", Size = UDim2.new(1, -110, 0, 20), Position = UDim2.fromOffset(10, 36), TextXAlignment = Enum.TextXAlignment.Left, StrokeT = 1, TextColor3 = Color3.fromRGB(255, 225, 74), Parent = carryChip })
local abilityLabel = label({ Text = "Pick up animals in your zoo!", Size = UDim2.new(1, -110, 0, 18), Position = UDim2.fromOffset(10, 60), TextXAlignment = Enum.TextXAlignment.Left, StrokeT = 1, TextColor3 = Color3.fromRGB(200, 210, 240), Parent = carryChip })
local dropBtn = new("TextButton", { Text = "DROP", Font = FONT, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(84, 44), AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -10, 1, -10), BackgroundColor3 = Color3.fromRGB(232, 51, 59), Parent = carryChip }, { corner(12), stroke(2), new("UIPadding", { PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 8) }) })
-- treadmill: STOP button and level bar (shown while running)
local treadHint = new("Frame", { Size = UDim2.fromOffset(360, 120), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -112), BackgroundTransparency = 1, Visible = false, Parent = gui })
local stopBtn = new("TextButton", { Text = "STOP", Font = Enum.Font.LuckiestGuy, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(160, 56), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), BackgroundColor3 = Color3.fromRGB(230, 40, 120), Parent = treadHint }, { corner(14), stroke(4, Color3.new(0, 0, 0)), new("UIPadding", { PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 8) }) })
local levelBar = new("Frame", { Size = UDim2.new(1, 0, 0, 34), Position = UDim2.fromOffset(0, 72), BackgroundColor3 = Color3.fromRGB(30, 30, 40), Parent = treadHint }, { corner(17), stroke(3, Color3.new(0, 0, 0)) })
local levelFill = new("Frame", { Size = UDim2.fromScale(0, 1), BackgroundColor3 = Color3.fromRGB(60, 170, 255), Parent = levelBar }, { corner(17) })
local levelText = label({ Text = "Level 1", Size = UDim2.new(0.5, -12, 1, -8), Position = UDim2.fromOffset(12, 4), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 2, Parent = levelBar })
local repText = label({ Text = "0/5", Size = UDim2.new(0.5, -12, 1, -8), Position = UDim2.new(0.5, 0, 0, 4), TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 2, Parent = levelBar })
local levelUpLabel = label({ Text = "LEVEL UP!", Font = Enum.Font.LuckiestGuy, Size = UDim2.fromOffset(520, 80), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.2), TextColor3 = Color3.fromRGB(255, 220, 40), StrokeT = 5, Visible = false, Parent = gui })
local levelUpSub = label({ Text = "Kick Power +5", Font = Enum.Font.LuckiestGuy, Size = UDim2.new(1, 0, 0.45, 0), Position = UDim2.fromScale(0, 1), TextColor3 = Color3.fromRGB(80, 200, 255), StrokeT = 3, Parent = levelUpLabel })

-- tutorial: what to do next, at the top of the screen
local stepLabel = label({ Text = "", Font = Enum.Font.LuckiestGuy, Size = UDim2.fromOffset(640, 44), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 14), StrokeT = 4, Parent = gui })

-- cinematic bars + zone banner while the ball flies
local barTop = new("Frame", { Size = UDim2.new(1, 0, 0.1, 0), Position = UDim2.fromScale(0, -0.1), Visible = false, BackgroundColor3 = Color3.new(0, 0, 0), BorderSizePixel = 0, ZIndex = 0, Parent = gui })
local barBottom = new("Frame", { Size = UDim2.new(1, 0, 0.1, 0), Position = UDim2.fromScale(0, 1), Visible = false, BackgroundColor3 = Color3.new(0, 0, 0), BorderSizePixel = 0, ZIndex = 0, Parent = gui })
local zoneBanner = label({ Text = "", Font = Enum.Font.LuckiestGuy, Size = UDim2.fromOffset(500, 70), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.11), TextColor3 = Color3.fromRGB(255, 240, 120), StrokeT = 4, Visible = false, Parent = gui })

-- rare catch announcement for the whole server
local announce = new("Frame", { Size = UDim2.fromOffset(460, 120), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 60), BackgroundColor3 = Color3.fromRGB(60, 220, 210), Visible = false, ZIndex = 20, Parent = gui }, { corner(18), stroke(4, Color3.new(0, 0, 0)), new("UIGradient", { Rotation = 90, Color = ColorSequence.new(Color3.fromRGB(120, 255, 230), Color3.fromRGB(40, 190, 200)) }) })
label({ Text = "🍀", Size = UDim2.fromOffset(110, 110), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(10, 40), StrokeT = 0, ZIndex = 22, Parent = announce })
local annWho = label({ Text = "", Font = Enum.Font.LuckiestGuy, Size = UDim2.new(1, -90, 0, 26), Position = UDim2.fromOffset(70, 8), StrokeT = 2, ZIndex = 21, Parent = announce })
local annWhat = label({ Text = "", Font = Enum.Font.LuckiestGuy, Size = UDim2.new(1, -90, 0, 44), Position = UDim2.fromOffset(70, 34), StrokeT = 3, ZIndex = 21, Parent = announce })
local annOdds = label({ Text = "", Font = Enum.Font.LuckiestGuy, Size = UDim2.new(1, -90, 0, 26), Position = UDim2.fromOffset(70, 82), StrokeT = 2, ZIndex = 21, Parent = announce })
label({ Text = "INSANE LUCK!", Font = Enum.Font.LuckiestGuy, Size = UDim2.fromOffset(190, 34), AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, 30, 0, 0), Rotation = 8, TextColor3 = Color3.fromRGB(120, 255, 80), StrokeT = 3, ZIndex = 23, Parent = announce })

-- distance chip (visible while the ball flies)
local distChip = new("Frame", { Size = UDim2.fromOffset(170, 64), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 12), BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 0.45, Visible = false, Parent = gui }, { corner(16) })
local distLabel = label({ Text = "0 m", Size = UDim2.new(1, -16, 0, 40), Position = UDim2.fromOffset(8, 2), Parent = distChip })
local zoneLabel = label({ Text = "Meadow", Size = UDim2.new(1, -16, 0, 18), Position = UDim2.fromOffset(8, 42), StrokeT = 1, Parent = distChip })

-- power meter
local meter = new("Frame", { Size = UDim2.new(0, 38, 0.36, 0), AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -150, 0.4, 0), BackgroundColor3 = WHITE, Parent = gui }, {
	corner(19), stroke(3, WHITE),
	new("UIGradient", { Rotation = -90, Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, Color3.fromRGB(232, 51, 59)),
		ColorSequenceKeypoint.new(0.45, Color3.fromRGB(255, 155, 41)),
		ColorSequenceKeypoint.new(0.78, Color3.fromRGB(255, 225, 74)),
		ColorSequenceKeypoint.new(0.88, Color3.fromRGB(68, 209, 107)),
		ColorSequenceKeypoint.new(1, Color3.fromRGB(68, 209, 107)),
	}) }),
})
local perfectBox = new("Frame", { Size = UDim2.new(1, 6, 1 - Config.PERFECT_AT, 0), Position = UDim2.fromOffset(-3, 0), BackgroundTransparency = 1, Parent = meter }, { corner(17), stroke(3, WHITE) })
local marker = new("Frame", { Size = UDim2.new(1.7, 0, 0, 9), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 1), BackgroundColor3 = WHITE, ZIndex = 3, Parent = meter }, { corner(5), stroke(2) })
label({ Text = "POWER", Size = UDim2.fromOffset(70, 20), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 1, 8), Parent = meter })

-- buttons
local bottom = new("Frame", { Size = UDim2.fromOffset(380, 84), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -18), BackgroundTransparency = 1, Parent = gui })
local kickBtn = new("TextButton", { Text = "KICK!", Font = TITLE, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(220, 80), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), BackgroundColor3 = Color3.fromRGB(255, 107, 26), AutoButtonColor = true, Parent = bottom }, { corner(22), stroke(5, Color3.new(0, 0, 0)), new("UIPadding", { PaddingTop = UDim.new(0, 10), PaddingBottom = UDim.new(0, 10) }) })
-- big square menu buttons on the left
local function sideButton(icon, text, color, y, right)
	local btn = new("TextButton", { Text = "", Size = UDim2.fromOffset(96, 96), AnchorPoint = Vector2.new(right and 1 or 0, 0.5), Position = right and UDim2.new(1, -18, 0.5, y) or UDim2.new(0, 18, 0.5, y), BackgroundColor3 = Color3.fromRGB(44, 44, 54), AutoButtonColor = true, Parent = gui }, { corner(20), stroke(4, Color3.new(0, 0, 0)) })
	new("Frame", { Size = UDim2.new(1, -12, 1, -12), Position = UDim2.fromOffset(6, 6), BackgroundColor3 = color, Parent = btn }, { corner(16), new("UIGradient", { Rotation = 90, Color = ColorSequence.new(WHITE, Color3.fromRGB(170, 170, 170)) }) })
	label({ Text = icon, Size = UDim2.new(1, -20, 1, -34), Position = UDim2.fromOffset(10, 6), StrokeT = 0, ZIndex = 2, Parent = btn })
	label({ Text = text, Font = TITLE, Size = UDim2.new(1.3, 0, 0, 34), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 1, -30), StrokeT = 3, ZIndex = 3, Parent = btn })
	return btn
end
local zooBtn = sideButton("🐾", "Animals", Color3.fromRGB(255, 150, 60), 90, true)
local storeBtn = sideButton("🛒", "Shop", Color3.fromRGB(255, 90, 110), 60)
local ballBtn = sideButton("⚽", "Balls", Color3.fromRGB(255, 210, 70), 210, true)
local adminBtn = new("TextButton", { Text = "ADMIN", Font = Enum.Font.LuckiestGuy, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(96, 40), Position = UDim2.fromOffset(70, 8), BackgroundColor3 = Color3.fromRGB(150, 60, 230), Visible = false, Parent = gui }, { corner(12), stroke(3, Color3.new(0, 0, 0)), new("UIPadding", { PaddingTop = UDim.new(0, 6), PaddingBottom = UDim.new(0, 6) }) })

local zooDot = new("Frame", { Size = UDim2.fromOffset(18, 18), Position = UDim2.new(1, -12, 0, -6), BackgroundColor3 = Color3.fromRGB(255, 59, 59), Visible = false, Parent = zooBtn }, { corner(9), stroke(2, WHITE) })

local hint = label({ Text = "Press KICK when the marker is at the top!", Size = UDim2.fromOffset(420, 26), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -110), Parent = gui })
local message = label({ Text = "", Size = UDim2.fromOffset(460, 34), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.62), TextColor3 = Color3.fromRGB(255, 225, 74), Visible = false, Parent = gui })
local perfectLabel = label({ Text = "PERFECT!", Size = UDim2.fromOffset(300, 70), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.36), Rotation = -6, TextColor3 = Color3.fromRGB(255, 207, 51), StrokeT = 4, Visible = false, Parent = gui })

-- catch popup
local popup = new("Frame", { Size = UDim2.fromOffset(380, 150), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.58), BackgroundTransparency = 1, Visible = false, Parent = gui })
local oddsPill = new("TextLabel", { Size = UDim2.fromOffset(120, 32), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), BackgroundColor3 = Color3.fromRGB(255, 207, 51), Font = FONT, TextScaled = true, TextColor3 = Color3.fromRGB(58, 37, 0), Text = "1 in 3", Parent = popup }, { corner(16), new("UIPadding", { PaddingTop = UDim.new(0, 4), PaddingBottom = UDim.new(0, 4) }) })
local popName = label({ Text = "", Font = Enum.Font.LuckiestGuy, Size = UDim2.new(1, 0, 0, 56), Position = UDim2.fromOffset(0, 36), StrokeT = 4, Parent = popup })
local newBadge = new("TextLabel", { Text = "NEW!", Font = Enum.Font.LuckiestGuy, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(110, 46), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, 20, 0, 70), Rotation = -12, BackgroundColor3 = Color3.fromRGB(255, 140, 20), Visible = false, Parent = popup }, { corner(10), stroke(4, Color3.new(0, 0, 0)), new("UIPadding", { PaddingTop = UDim.new(0, 6), PaddingBottom = UDim.new(0, 6) }) })
-- bricks that hide the animal's name until it is revealed
local nameCover = new("Frame", { Size = UDim2.new(0.9, 0, 0, 60), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 34), BackgroundTransparency = 1, ClipsDescendants = false, ZIndex = 5, Visible = false, Parent = popup })
do
	local cols = { Color3.fromRGB(255, 90, 90), Color3.fromRGB(255, 190, 40), Color3.fromRGB(80, 200, 90), Color3.fromRGB(60, 160, 255), Color3.fromRGB(170, 90, 255), Color3.fromRGB(255, 120, 200) }
	for i = 0, 5 do
		local home = UDim2.new(i / 6, 0, 0, 0)
		local b = new("Frame", { Size = UDim2.new(1 / 6, -2, 1, 0), Position = home, BackgroundColor3 = cols[i + 1], ZIndex = 6, Parent = nameCover }, { corner(8), stroke(3, Color3.new(0, 0, 0)), new("TextLabel", { Text = "?", Font = Enum.Font.LuckiestGuy, TextScaled = true, TextColor3 = WHITE, BackgroundTransparency = 1, Size = UDim2.fromScale(1, 0.8), Position = UDim2.fromScale(0, 0.1), ZIndex = 7 }) })
		b:SetAttribute("Home", home)
	end
end
local popNew = label({ Text = "", Size = UDim2.new(1, 0, 0, 24), Position = UDim2.fromOffset(0, 90), TextColor3 = Color3.fromRGB(255, 207, 51), Parent = popup })
local popEarn = label({ Text = "", Size = UDim2.new(1, 0, 0, 26), Position = UDim2.fromOffset(0, 116), TextColor3 = Color3.fromRGB(125, 255, 138), Parent = popup })

-- panels
local function panel(title)
	local p = new("Frame", { Size = UDim2.fromScale(0.9, 0.8), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), BackgroundColor3 = Color3.fromRGB(44, 46, 58), Visible = false, ZIndex = 10, Parent = gui }, {
		corner(22), stroke(5, Color3.new(0, 0, 0)), new("UISizeConstraint", { MaxSize = Vector2.new(600, 640) }),
	})
	local header = new("Frame", { Size = UDim2.new(1, 0, 0, 66), BackgroundColor3 = Color3.fromRGB(255, 160, 30), ZIndex = 11, Parent = p }, {
		corner(22), new("UIGradient", { Rotation = 90, Color = ColorSequence.new(Color3.fromRGB(255, 215, 60), Color3.fromRGB(255, 140, 20)) }),
	})
	new("Frame", { Size = UDim2.new(1, 0, 0, 22), Position = UDim2.new(0, 0, 1, -22), BackgroundColor3 = Color3.fromRGB(255, 140, 20), BorderSizePixel = 0, ZIndex = 11, Parent = header })
	label({ Text = title, Font = TITLE, Size = UDim2.new(1, -110, 0, 44), Position = UDim2.fromOffset(20, 12), TextXAlignment = Enum.TextXAlignment.Left, StrokeT = 3, ZIndex = 12, Parent = p })
	local close = new("TextButton", { Text = "X", Font = TITLE, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(52, 52), AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -8, 0, 7), BackgroundColor3 = Color3.fromRGB(232, 51, 59), ZIndex = 12, Parent = p }, { corner(12), stroke(3, Color3.new(0, 0, 0)), new("UIPadding", { PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 8) }) })
	local list = new("ScrollingFrame", { Size = UDim2.new(1, -24, 1, -84), Position = UDim2.fromOffset(12, 76), BackgroundTransparency = 1, BorderSizePixel = 0, ScrollBarThickness = 6, AutomaticCanvasSize = Enum.AutomaticSize.Y, CanvasSize = UDim2.new(), ZIndex = 11, Parent = p })
	close.Activated:Connect(function()
		p.Visible = false
	end)
	return p, list
end

local upPanel, upList = panel("Shop")
new("UIListLayout", { Padding = UDim.new(0, 10), Parent = upList })
local zooPanel, zooList = panel("My Zoo")
local ballPanel, ballList = panel("Balls")
new("UIListLayout", { Padding = UDim.new(0, 10), SortOrder = Enum.SortOrder.LayoutOrder, Parent = ballList })
local adminPanel, adminList = panel("Admin Panel")
new("UIListLayout", { Padding = UDim.new(0, 8), SortOrder = Enum.SortOrder.LayoutOrder, Parent = adminList })
new("UIGridLayout", { CellSize = UDim2.fromOffset(150, 212), CellPadding = UDim2.fromOffset(10, 10), SortOrder = Enum.SortOrder.LayoutOrder, Parent = zooList })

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

local carriedOnce, shopOpened = false, false -- tutorial progress

local function decode(raw, default)
	if not raw then
		return default
	end
	local ok, t = pcall(HttpService.JSONDecode, HttpService, raw)
	return ok and type(t) == "table" and t or default
end

local function petsOf(plr)
	return decode(plr:GetAttribute("Pets"), {})
end

local function pets()
	return petsOf(player)
end

local function treads()
	return decode(player:GetAttribute("Treads"), { basic = true })
end

local function countIn(list, id)
	local n = 0
	for _, v in ipairs(list) do
		if v == id then
			n = n + 1
		end
	end
	return n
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
		local gn = decode(player:GetAttribute("Giants"), {})[a.id]
		if gn and gn > 0 then
			new("TextLabel", { Text = "GIANT x" .. gn, Font = Enum.Font.LuckiestGuy, TextScaled = true, TextColor3 = WHITE, BackgroundColor3 = Color3.fromRGB(255, 160, 20), Size = UDim2.fromOffset(86, 24), AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, 4, 0, -6), Rotation = 8, ZIndex = 14, Parent = cell }, { corner(8), stroke(2, Color3.new(0, 0, 0)) })
			-- the giant can follow you or live in your zoo pen
			local following = player:GetAttribute("Giant") == a.id
			local gb = new("TextButton", { Text = following and "GIANT: TO ZOO" or "GIANT: FOLLOW", Font = FONT, TextScaled = true, TextColor3 = WHITE, BackgroundColor3 = following and Color3.fromRGB(150, 90, 230) or Color3.fromRGB(255, 160, 20), Size = UDim2.new(1, -20, 0, 22), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -50), ZIndex = 14, Parent = cell }, { corner(8), new("UIPadding", { PaddingTop = UDim.new(0, 3), PaddingBottom = UDim.new(0, 3) }) })
			gb.Activated:Connect(function()
				Remotes.Guard:InvokeServer(not following and a.id or nil)
			end)
		end
		local zoneName = Config.zoneAt(0).name
		for _, zz in ipairs(Config.ZONES) do
			if zz.id == a.zone then
				zoneName = zz.name
			end
		end
		label({ Text = a.zone == "egg" and ("Mystery Egg - " .. a.chance .. "%") or (zoneName .. " - 1 in " .. a.odds), Size = UDim2.new(1, -10, 0, 16), Position = UDim2.fromOffset(5, 78), StrokeT = 1, TextColor3 = Color3.fromRGB(200, 210, 240), ZIndex = 13, Parent = cell })
		label({ Text = "+$" .. Config.format(select(2, Config.statsFor(a, Config.eggRef(z, decode(player:GetAttribute("Giants"), {}))))) .. "/s", Size = UDim2.new(1, -10, 0, 16), Position = UDim2.fromOffset(5, 97), StrokeT = 1, TextColor3 = Color3.fromRGB(125, 255, 138), ZIndex = 13, Parent = cell })
		local ab = a.ability and Config.ABILITIES[a.ability]
		label({ Text = "Power +" .. math.floor(a.power * 100 + 0.5) .. "%" .. (ab and (" | " .. ab.name) or ""), Size = UDim2.new(1, -10, 0, 16), Position = UDim2.fromOffset(5, 116), StrokeT = 1, TextColor3 = Color3.fromRGB(255, 225, 74), ZIndex = 13, Parent = cell })
		if n > 0 then
			local held = countIn(pets(), a.id)
			local canCarry = held < n and #pets() < Config.carrySlots(level("slots") + Config.extraSlots(decode(player:GetAttribute("Passes"), {})))
			local btn = new("TextButton", { Text = held > 0 and ("DROP (" .. held .. ")") or "CARRY", Font = FONT, TextScaled = true, TextColor3 = WHITE, Size = UDim2.new(1, -20, 0, 36), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -8), BackgroundColor3 = held > 0 and Color3.fromRGB(232, 51, 59) or (canCarry and Color3.fromRGB(68, 209, 107) or Color3.fromRGB(107, 115, 149)), ZIndex = 13, Parent = cell }, { corner(10), new("UIPadding", { PaddingTop = UDim.new(0, 6), PaddingBottom = UDim.new(0, 6) }) })
			btn.Activated:Connect(function()
				if held > 0 then
					DropFn:InvokeServer(a.id)
				elseif canCarry then
					CarryFn:InvokeServer(a.id)
				else
					showMessage("Your hands are full! Buy more Pet Slots")
				end
			end)
		end
	end
end

zooBtn.Activated:Connect(function()
	upPanel.Visible = false
	zooPanel.Visible = not zooPanel.Visible
	zooDot.Visible = false
	renderZoo()
end)

------------------------------------------------------------- balls shop
local function ownedBalls()
	return decode(player:GetAttribute("Balls"), { classic = true })
end

local function renderBalls()
	for _, c in ipairs(ballList:GetChildren()) do
		if c:IsA("Frame") then
			c:Destroy()
		end
	end
	local owned = ownedBalls()
	local equipped = player:GetAttribute("Ball") or "classic"
	local money = player:GetAttribute("Money") or 0
	for i, b in ipairs(Config.BALLS) do
		local row = new("Frame", { Size = UDim2.new(1, -8, 0, 84), BackgroundColor3 = Color3.fromRGB(48, 58, 99), LayoutOrder = i, ZIndex = 12, Parent = ballList }, { corner(16) })
		local tpl = game:GetService("ReplicatedStorage"):FindFirstChild("KickZooBalls")
		tpl = tpl and tpl:FindFirstChild(b.id)
		if tpl then
			-- a little 3D view of the real ball
			local vp = new("ViewportFrame", { Size = UDim2.fromOffset(70, 70), Position = UDim2.fromOffset(6, 7), BackgroundTransparency = 1, Ambient = Color3.fromRGB(170, 170, 170), LightDirection = Vector3.new(-1, -1, -1), ZIndex = 13, Parent = row })
			local cam = new("Camera", { FieldOfView = 30, CFrame = CFrame.lookAt(Vector3.new(0, 0.8, 4.6), Vector3.zero), Parent = vp })
			vp.CurrentCamera = cam
			local c = tpl:Clone()
			c:PivotTo(CFrame.Angles(0.3, i * 0.8, 0))
			c.Parent = vp
		else
			new("Frame", { Size = UDim2.fromOffset(56, 56), Position = UDim2.fromOffset(12, 14), BackgroundColor3 = b.color, ZIndex = 13, Parent = row }, { corner(28), stroke(4, b.accent) })
		end
		label({ Text = b.name, Font = TITLE, Size = UDim2.new(1, -230, 0, 32), Position = UDim2.fromOffset(80, 10), TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 13, Parent = row })
		label({ Text = string.format("+%d%% distance   x%.1f luck", math.floor((b.dist - 1) * 100 + 0.5), b.luck), Size = UDim2.new(1, -230, 0, 22), Position = UDim2.fromOffset(80, 48), TextXAlignment = Enum.TextXAlignment.Left, StrokeT = 1, TextColor3 = Color3.fromRGB(255, 225, 74), ZIndex = 13, Parent = row })
		local text, color
		if equipped == b.id then
			text, color = "EQUIPPED", Color3.fromRGB(107, 115, 149)
		elseif owned[b.id] then
			text, color = "EQUIP", Color3.fromRGB(47, 140, 255)
		else
			text, color = "$" .. Config.format(b.cost), (money >= b.cost) and Color3.fromRGB(68, 209, 107) or Color3.fromRGB(232, 51, 59)
		end
		local btn = new("TextButton", { Text = text, Font = TITLE, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(130, 52), AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -12, 0.5, 0), BackgroundColor3 = color, ZIndex = 13, Parent = row }, { corner(12), stroke(3, Color3.new(0, 0, 0)), new("UIPadding", { PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 8) }) })
		btn.Activated:Connect(function()
			if equipped == b.id then
				return
			end
			local ok, why = BallFn:InvokeServer(b.id)
			if not ok and why == "money" then
				showMessage("Not enough money yet!")
			end
			renderBalls()
		end)
	end
end

local function openBalls()
	upPanel.Visible = false
	zooPanel.Visible = false
	adminPanel.Visible = false
	ballPanel.Visible = true
	renderBalls()
end
ballBtn.Activated:Connect(function()
	if ballPanel.Visible then
		ballPanel.Visible = false
	else
		openBalls()
	end
end)
player:GetAttributeChangedSignal("Balls"):Connect(function()
	if ballPanel.Visible then
		renderBalls()
	end
end)

------------------------------------------------------------ Robux store
do
	local MarketplaceService = game:GetService("MarketplaceService")
	local StoreFn = Remotes:WaitForChild("Store")
	local storePanel, storeList = panel("Shop")
	storePanel.Name = "StorePanel"
	storePanel:FindFirstChildOfClass("UISizeConstraint").MaxSize = Vector2.new(860, 680)
	storePanel.BackgroundColor3 = Color3.fromRGB(38, 40, 48)
	do -- shiny header: light streaks over the orange and a cream title
		local header = storePanel:FindFirstChildWhichIsA("Frame")
		if header then
			header.ClipsDescendants = true
			for k, x in ipairs({ 0.55, 0.62, 0.7 }) do
				new("Frame", { Size = UDim2.new(0, k == 2 and 40 or 18, 2, 0), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(x, 0.5), Rotation = 25, BackgroundColor3 = WHITE, BackgroundTransparency = 0.78, BorderSizePixel = 0, ZIndex = 11, Parent = header })
			end
		end
		for _, l in ipairs(storePanel:GetChildren()) do
			if l:IsA("TextLabel") and l.Text == "Shop" then
				l.TextColor3 = Color3.fromRGB(255, 248, 225)
			end
		end
	end
	local RBX = utf8.char(0xE002) .. " "
	local TweenService = game:GetService("TweenService")
	local RARITY = { [50] = Color3.fromRGB(90, 220, 110), [30] = Color3.fromRGB(70, 160, 255), [15] = Color3.fromRGB(190, 90, 255), [5] = Color3.fromRGB(255, 190, 30) }

	-- a little 3D view of an animal model (standing still)
	local function animalView(id, parent, props, black)
		local data = ModelData.animals[id]
		local vp = new("ViewportFrame", props)
		vp.BackgroundTransparency = 1
		vp.Ambient = Color3.fromRGB(180, 180, 180)
		vp.LightDirection = Vector3.new(-1, -1.5, -1)
		vp.Parent = parent
		if not data then
			return vp
		end
		local m = new("Model", { Parent = vp })
		local lo, hi = Vector3.one * 1e9, -Vector3.one * 1e9
		for _, p in ipairs(data.parts) do
			local cf = CFrame.new(p.cf[1], p.cf[2], p.cf[3], p.cf[4], p.cf[5], p.cf[6], p.cf[7])
			local size = Vector3.new(p.s[1], p.s[2], p.s[3])
			new("Part", { Anchored = true, Size = size, CFrame = cf, Color = black and Color3.new(0, 0, 0) or Color3.fromRGB(p.c[1], p.c[2], p.c[3]), Material = (p.n and not black) and Enum.Material.Neon or Enum.Material.SmoothPlastic, Parent = m })
			lo = lo:Min(cf.Position - size / 2)
			hi = hi:Max(cf.Position + size / 2)
		end
		local center, ext = (lo + hi) / 2, (hi - lo).Magnitude
		local cam = new("Camera", { FieldOfView = 35, CFrame = CFrame.lookAt(center + Vector3.new(-0.9, 0.5, -1.4).Unit * ext * 1.2, center), Parent = vp })
		vp.CurrentCamera = cam
		return vp
	end

	local function eggTagline(a)
		if a.eggGiant then
			return "GIANT! +" .. math.floor(a.boost * 100) .. "% stronger"
		end
		return "+" .. math.floor(a.boost * 100) .. "% stronger than your best"
	end

	local buy -- set below
	local ORANGE = Color3.fromRGB(255, 150, 20)
	local TAGS = {
		["Good Value"] = { Color3.fromRGB(40, 140, 255), Color3.fromRGB(20, 90, 220) },
		["Great Value"] = { Color3.fromRGB(255, 190, 30), Color3.fromRGB(255, 110, 20) },
		["Most Value"] = { Color3.fromRGB(255, 90, 60), Color3.fromRGB(230, 60, 255) },
	}
	local function grad(a, b, rot)
		return new("UIGradient", { Rotation = rot or 90, Color = ColorSequence.new(a, b) })
	end
	local function pill(parent, text, props)
		local f = new("Frame", { BackgroundColor3 = Color3.fromRGB(25, 25, 40), BackgroundTransparency = 0.25, ZIndex = 14, Parent = parent }, { corner(12) })
		for k, v in pairs(props or {}) do
			f[k] = v
		end
		label({ Text = text, Font = TITLE, Size = UDim2.new(1, -12, 1, -6), Position = UDim2.fromOffset(6, 3), StrokeT = 2, ZIndex = 15, Parent = f })
		return f
	end
	-- sun rays behind a picture (thin rotated bars, clipped by the card)
	local function rays(parent, color, z)
		local holder = new("Frame", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = z, Parent = parent }, { corner(12) })
		for k = 0, 5 do
			new("Frame", { Size = UDim2.new(0, 16, 2.2, 0), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.45), Rotation = k * 30, BackgroundColor3 = color, BackgroundTransparency = 0.82, BorderSizePixel = 0, ZIndex = z, Parent = holder })
		end
		new("Frame", { Size = UDim2.fromScale(0.75, 0.75), SizeConstraint = Enum.SizeConstraint.RelativeYY, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.45), BackgroundColor3 = color, BackgroundTransparency = 0.8, ZIndex = z, Parent = holder }, { corner(999) })
		return holder
	end
	local function priceButton(parent, it, owned, props)
		local b = new("TextButton", { Text = "", BackgroundColor3 = owned and Color3.fromRGB(107, 115, 149) or Color3.fromRGB(80, 220, 60), AutoButtonColor = not owned, ZIndex = 15, Parent = parent }, {
			corner(12), stroke(3, Color3.fromRGB(20, 60, 10)), owned and nil or grad(Color3.fromRGB(150, 255, 90), Color3.fromRGB(40, 180, 30)),
		})
		for k, v in pairs(props) do
			b[k] = v
		end
		label({ Text = owned and "OWNED" or (it.kind == "free" and "CLAIM!" or (RBX .. it.robux)), Font = TITLE, Size = UDim2.new(1, -12, 1, -10), Position = UDim2.fromOffset(6, 5), StrokeT = 3, ZIndex = 16, Parent = b })
		b.Activated:Connect(function()
			if not owned then
				buy(it)
			end
		end)
		return b
	end
	local function sectionHeader(text, order)
		local h = new("Frame", { Size = UDim2.new(1, -8, 0, 50), BackgroundTransparency = 1, LayoutOrder = order, ZIndex = 12, Parent = storeList })
		new("Frame", { Size = UDim2.new(1, -20, 0, 3), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), BackgroundColor3 = Color3.fromRGB(90, 95, 120), BorderSizePixel = 0, ZIndex = 12, Parent = h })
		pill(h, text, { Size = UDim2.fromOffset(280, 44), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), BackgroundColor3 = Color3.fromRGB(40, 44, 66), BackgroundTransparency = 0 })
	end

	-- a slowly turning 3D toy egg in a little viewport
	local spin = {}
	local function eggView(parent, props, stand, ca, cb)
		local vp = new("ViewportFrame", props)
		vp.BackgroundTransparency = 1
		vp.Ambient = Color3.fromRGB(200, 190, 225)
		vp.LightColor = Color3.fromRGB(255, 250, 240)
		vp.LightDirection = Vector3.new(-1, -1, -1.2)
		vp.Parent = parent
		local m = BlockRig.egg(vp, CFrame.new(), ca or Color3.fromRGB(120, 70, 230), cb or Color3.fromRGB(255, 110, 220), stand and 0.22 or 0.4)
		if stand then
			BlockRig.eggStand(vp, CFrame.new(0, -2.75, 0), ca or Color3.fromRGB(120, 70, 230), cb or Color3.fromRGB(255, 110, 220))
		end
		local cam = new("Camera", { FieldOfView = 30, CFrame = stand and CFrame.lookAt(Vector3.new(-3.5, 3.4, -11.5), Vector3.new(0, -0.7, 0)) or CFrame.lookAt(Vector3.new(-2, 1.8, -10.5), Vector3.new(0, 0, 0)), Parent = vp })
		vp.CurrentCamera = cam
		table.insert(spin, { m = m, t = math.random() * 6 })
		return vp, m
	end
	RunService.RenderStepped:Connect(function(dt)
		for i = #spin, 1, -1 do
			local e = spin[i]
			if not e.m.Parent then
				table.remove(spin, i)
			else
				e.t = e.t + dt
				e.m:PivotTo(CFrame.new(0, 0.1 + math.sin(e.t * 2) * 0.15, 0) * CFrame.Angles(0, e.t * 0.6, math.sin(e.t * 1.3) * 0.05))
			end
		end
	end)

	local function renderEgg(order)
		local box = new("Frame", { Size = UDim2.new(1, -8, 0, 350), BackgroundColor3 = WHITE, LayoutOrder = order, ClipsDescendants = true, ZIndex = 12, Parent = storeList }, {
			corner(18), stroke(5, Color3.fromRGB(255, 200, 255)), grad(Color3.fromRGB(110, 60, 230), Color3.fromRGB(40, 30, 120), 90),
		})
		-- a glowing band across the sky and a few twinkling stars
		new("Frame", { Size = UDim2.new(1.2, 0, 0, 90), Position = UDim2.new(-0.1, 0, 0, 50), Rotation = -4, BackgroundColor3 = WHITE, BackgroundTransparency = 0, BorderSizePixel = 0, ZIndex = 12, Parent = box }, {
			new("UIGradient", { Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 120, 230)), ColorSequenceKeypoint.new(0.5, Color3.fromRGB(120, 230, 255)), ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 220, 110)) }), Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.5, 0.55), NumberSequenceKeypoint.new(1, 1) }), Rotation = 90 }),
		})
		for _, st in ipairs({ { 0.36, 0.2, 22 }, { 0.6, 0.16, 14 }, { 0.93, 0.33, 18 }, { 0.04, 0.32, 16 }, { 0.5, 0.3, 10 }, { 0.78, 0.2, 12 }, { 0.2, 0.9, 14 } }) do
			local star = new("Frame", { Size = UDim2.fromOffset(st[3], st[3]), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(st[1], st[2]), Rotation = 45, BackgroundColor3 = Color3.fromRGB(255, 245, 210), BorderSizePixel = 0, ZIndex = 13, Parent = box }, { corner(3) })
			new("Frame", { Size = UDim2.fromScale(0.5, 0.5), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), BackgroundColor3 = WHITE, BorderSizePixel = 0, ZIndex = 13, Parent = star })
		end
		label({ Text = "MYSTERY EGG", Font = TITLE, Size = UDim2.fromOffset(280, 44), Position = UDim2.fromOffset(18, 10), TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = Color3.fromRGB(255, 235, 255), StrokeT = 4, ZIndex = 15, Parent = box })
		local newTag = new("Frame", { Size = UDim2.fromOffset(92, 34), Position = UDim2.fromOffset(292, 16), BackgroundColor3 = WHITE, ZIndex = 15, Parent = box }, {
			corner(10), stroke(3, Color3.fromRGB(20, 20, 30)), new("UIGradient", { Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, Color3.fromRGB(80, 220, 255)), ColorSequenceKeypoint.new(0.5, Color3.fromRGB(120, 255, 120)), ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 230, 60)) }) }),
		})
		label({ Text = "New!", Font = TITLE, Size = UDim2.new(1, -10, 1, -6), Position = UDim2.fromOffset(5, 3), StrokeT = 3, ZIndex = 16, Parent = newTag })
		pill(box, "ODDS", { Size = UDim2.fromOffset(140, 40), AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -14, 0, 12), BackgroundColor3 = Color3.fromRGB(20, 16, 40), BackgroundTransparency = 0 })
		-- the egg standing on a glowing stand
		local sun = new("Frame", { Size = UDim2.fromOffset(240, 240), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(118, 190), BackgroundTransparency = 1, ZIndex = 12, Parent = box })
		rays(sun, Color3.fromRGB(255, 220, 250), 12)
		eggView(box, { Size = UDim2.fromOffset(230, 290), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(118, 198), ZIndex = 14 }, true)
		-- what can hatch: bigger and brighter the rarer it is
		local right = new("Frame", { Size = UDim2.new(1, -250, 0, 170), Position = UDim2.fromOffset(240, 66), BackgroundTransparency = 1, ZIndex = 13, Parent = box }, {
			new("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, Padding = UDim.new(0, 8), VerticalAlignment = Enum.VerticalAlignment.Bottom, HorizontalAlignment = Enum.HorizontalAlignment.Center, SortOrder = Enum.SortOrder.LayoutOrder }),
		})
		local n = #Config.EGG_PETS
		for i, a in ipairs(Config.EGG_PETS) do
			local rc = RARITY[a.chance] or WHITE
			local last = i == n
			local sz = 104 + (i - 1) * 10
			local cell = new("Frame", { Size = UDim2.fromOffset(sz, sz + 32), BackgroundTransparency = 1, LayoutOrder = i, ZIndex = 13, Parent = right })
			label({ Text = a.chance .. "%", Font = TITLE, Size = UDim2.new(1, 0, 0, 30), TextColor3 = Color3.fromRGB(255, 225, 60), StrokeT = 3, ZIndex = 15, Parent = cell })
			local tile = new("Frame", { Size = UDim2.new(1, 0, 1, -32), Position = UDim2.fromOffset(0, 32), BackgroundColor3 = Color3.fromRGB(22, 20, 44), ZIndex = 13, Parent = cell }, {
				corner(10), stroke(last and 4 or 3, last and ORANGE or Color3.fromRGB(10, 10, 20)),
			})
			rays(tile, rc:Lerp(WHITE, 0.4), 13)
			animalView(a.id, tile, { Size = UDim2.new(1, -8, 1, -30), Position = UDim2.fromOffset(4, 2), ZIndex = 14 })
			local chip = new("Frame", { Size = UDim2.new(1, -12, 0, 24), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -4), BackgroundColor3 = Color3.fromRGB(10, 30, 15), BackgroundTransparency = 0.25, ZIndex = 15, Parent = tile }, { corner(10) })
			label({ Text = "💵 " .. (a.eggGiant and "GIANT " or "") .. "+" .. math.floor(a.boost * 100) .. "%", Font = TITLE, Size = UDim2.new(1, -8, 1, -4), Position = UDim2.fromOffset(4, 2), StrokeT = 2, ZIndex = 16, Parent = chip })
		end
		-- buy buttons: "Buy xN" above a big yellow-orange button
		local btns = new("Frame", { Size = UDim2.new(1, -250, 0, 84), Position = UDim2.new(0, 240, 1, -94), BackgroundTransparency = 1, ZIndex = 13, Parent = box }, {
			new("UIGridLayout", { CellSize = UDim2.new(0.25, -8, 1, 0), CellPadding = UDim2.fromOffset(8, 0), SortOrder = Enum.SortOrder.LayoutOrder }),
		})
		for _, it in ipairs(Config.STORE) do
			if it.hatch then
				local cell = new("Frame", { BackgroundTransparency = 1, LayoutOrder = it.hatch, ZIndex = 13, Parent = btns })
				label({ Text = "Buy x" .. it.hatch, Font = TITLE, Size = UDim2.new(1, 0, 0, 24), StrokeT = 3, ZIndex = 15, Parent = cell })
				local b = new("TextButton", { Text = "", Size = UDim2.new(1, 0, 1, -26), Position = UDim2.fromOffset(0, 26), BackgroundColor3 = WHITE, ZIndex = 15, Parent = cell }, {
					corner(14), stroke(4, Color3.fromRGB(70, 30, 0)), grad(Color3.fromRGB(255, 225, 60), Color3.fromRGB(255, 120, 10)),
				})
				label({ Text = RBX .. it.robux, Font = TITLE, Size = UDim2.new(1, -12, 1, -12), Position = UDim2.fromOffset(6, 6), StrokeT = 3, ZIndex = 16, Parent = b })
				b.Activated:Connect(function()
					buy(it)
				end)
			end
		end
	end

	-- hatching: the eggs wobble, crack and show what came out
	local hatchGui = new("Frame", { Name = "Hatch", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 0.35, Visible = false, ZIndex = 30, Parent = gui })
	local function playHatch(list)
		hatchGui:ClearAllChildren()
		hatchGui.Visible = true
		local n = #list
		local cols = n <= 3 and n or (n <= 8 and 4 or 8)
		local cell = n == 1 and 220 or (n <= 8 and 150 or 100)
		local grid = new("Frame", { Size = UDim2.fromOffset(cols * (cell + 10), math.ceil(n / cols) * (cell + 40)), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.48), BackgroundTransparency = 1, ZIndex = 31, Parent = hatchGui }, {
			new("UIGridLayout", { CellSize = UDim2.fromOffset(cell, cell + 30), CellPadding = UDim2.fromOffset(10, 10), HorizontalAlignment = Enum.HorizontalAlignment.Center, SortOrder = Enum.SortOrder.LayoutOrder }),
		})
		local eggs = {}
		for i, id in ipairs(list) do
			local slot = new("Frame", { BackgroundTransparency = 1, LayoutOrder = i, ZIndex = 31, Parent = grid })
			local egg = eggView(slot, { Size = UDim2.fromScale(0.9, 0.9), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.45), ZIndex = 32 })
			eggs[i] = { slot = slot, egg = egg, id = id }
		end
		-- wobble faster and faster
		for k = 1, 8 do
			for _, e in ipairs(eggs) do
				e.egg.Rotation = (k % 2 == 0 and 1 or -1) * (6 + k * 2)
			end
			task.wait(0.22 - k * 0.018)
		end
		local best = nil
		for i, e in ipairs(eggs) do
			local a = Config.ANIMAL_BY_ID[e.id]
			local rc = RARITY[a.chance] or WHITE
			e.egg:Destroy()
			local burst = new("Frame", { Size = UDim2.fromScale(0.2, 0.2), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.45), BackgroundColor3 = rc, ZIndex = 31, Parent = e.slot }, { corner(999) })
			TweenService:Create(burst, TweenInfo.new(0.4), { Size = UDim2.fromScale(1.2, 1.2), BackgroundTransparency = 1 }):Play()
			animalView(e.id, e.slot, { Size = UDim2.fromScale(1, 0.85), ZIndex = 33 })
			label({ Text = (a.eggGiant and "GIANT " or "") .. a.name, Font = TITLE, Size = UDim2.new(1, 0, 0, 26), Position = UDim2.new(0, 0, 1, -30), TextColor3 = rc, StrokeT = 3, ZIndex = 34, Parent = e.slot })
			if not best or a.chance < best.chance then
				best = a
			end
			task.wait(n > 8 and 0.08 or 0.18)
		end
		if best then
			showMessage(best.eggGiant and "🐲 A GIANT " .. best.name .. "!!!" or ("You got a " .. best.name .. "!"))
		end
		local ok = new("TextButton", { Text = "AWESOME!", Font = TITLE, TextScaled = true, TextColor3 = WHITE, Size = UDim2.fromOffset(220, 60), AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -30), BackgroundColor3 = Color3.fromRGB(68, 209, 107), ZIndex = 35, Parent = hatchGui }, { corner(14), stroke(4, Color3.new(0, 0, 0)), new("UIPadding", { PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 8) }) })
		ok.Activated:Connect(function()
			hatchGui.Visible = false
			hatchGui:ClearAllChildren()
		end)
	end
	new("UIListLayout", { Padding = UDim.new(0, 10), SortOrder = Enum.SortOrder.LayoutOrder, Parent = storeList })
	local others = { upPanel, zooPanel, ballPanel, adminPanel }
	for _, o in ipairs(others) do
		o:GetPropertyChangedSignal("Visible"):Connect(function()
			if o.Visible then
				storePanel.Visible = false
			end
		end)
	end

	local function render()
		for _, c in ipairs(storeList:GetChildren()) do
			if c:IsA("Frame") or c:IsA("TextLabel") then
				c:Destroy()
			end
		end
		local passes = decode(player:GetAttribute("Passes"), {})
		local income = player:GetAttribute("Income") or 0
		local strength = player:GetAttribute("Strength") or 0
		local order, lastSection, grid = 1, nil, nil
		renderEgg(1)
		for _, it in ipairs(Config.STORE) do
			if it.hatch then
				continue
			end
			local wide = it.kind == "pass" or it.kind == "free"
			if it.section ~= lastSection then
				lastSection = it.section
				order = order + 1
				sectionHeader(it.section, order)
				order = order + 1
				grid = new("Frame", { Size = UDim2.new(1, -8, 0, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundTransparency = 1, LayoutOrder = order, ZIndex = 12, Parent = storeList }, {
					new("UIGridLayout", { CellSize = wide and UDim2.new(0.5, -8, 0, 190) or UDim2.new(0.25, -8, 0, 230), CellPadding = UDim2.fromOffset(10, 12), HorizontalAlignment = Enum.HorizontalAlignment.Center, SortOrder = Enum.SortOrder.LayoutOrder }),
				})
			end
			local owned = (it.kind == "pass" and passes[it.id]) or (it.kind == "free" and player:GetAttribute("FreeClaimed"))
			local card = new("Frame", { BackgroundColor3 = WHITE, ZIndex = 12, Parent = grid }, {
				corner(16), stroke(4, it.color:Lerp(Color3.new(0, 0, 0), 0.55)), grad(it.color:Lerp(WHITE, 0.3), it.color:Lerp(Color3.new(0, 0, 0), 0.25), 25),
			})
			if wide then
				-- big gamepass / free item card: title, round icon on the left, text and button on the right
				label({ Text = it.name, Font = TITLE, Size = UDim2.new(1, -20, 0, 40), Position = UDim2.fromOffset(12, 6), TextXAlignment = Enum.TextXAlignment.Left, StrokeT = 4, ZIndex = 14, Parent = card })
				local circle = new("Frame", { Size = UDim2.fromOffset(120, 120), Position = UDim2.fromOffset(12, 54), BackgroundColor3 = WHITE, BackgroundTransparency = 0.6, ZIndex = 13, Parent = card }, { corner(999) })
				if it.animal then
					animalView(it.animal, circle, { Size = UDim2.fromScale(1, 1), ZIndex = 14 })
				else
					label({ Text = it.icon, Size = UDim2.fromScale(0.7, 0.7), AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), StrokeT = 0, ZIndex = 14, Parent = circle })
				end
				local extra = it.animal and Config.ANIMAL_BY_ID[it.animal] and ("\n+$" .. Config.format(Config.ANIMAL_BY_ID[it.animal].income) .. "/s") or ""
				label({ Text = it.desc .. extra, Size = UDim2.new(1, -156, 0, 66), Position = UDim2.fromOffset(144, 50), TextWrapped = true, StrokeT = 3, ZIndex = 14, Parent = card })
				priceButton(card, it, owned, { Size = UDim2.new(1, -160, 0, 52), Position = UDim2.new(0, 146, 1, -62) })
			else
				if it.tag then
					local tc = TAGS[it.tag]
					local t = new("Frame", { Size = UDim2.new(1, -16, 0, 30), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, -10), BackgroundColor3 = WHITE, ZIndex = 15, Parent = card }, { corner(12), stroke(3, Color3.new(0, 0, 0)), grad(tc[1], tc[2], 0) })
					label({ Text = it.tag, Font = TITLE, Size = UDim2.new(1, -8, 1, -6), Position = UDim2.fromOffset(4, 3), StrokeT = 2, ZIndex = 16, Parent = t })
				end
				rays(card, WHITE, 12)
				if it.egg then
					local EGGC = { rare = { Color3.fromRGB(70, 170, 255), Color3.fromRGB(255, 255, 255) }, secret = { Color3.fromRGB(120, 40, 200), Color3.fromRGB(80, 255, 220) }, giant = { Color3.fromRGB(255, 120, 20), Color3.fromRGB(255, 240, 90) } }
					local ec = EGGC[it.egg] or EGGC.rare
					eggView(card, { Size = UDim2.fromOffset(110, 110), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 20), ZIndex = 14 }, false, ec[1], ec[2])
				else
					label({ Text = it.icon, Size = UDim2.fromOffset(96, 96), AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 28), StrokeT = 0, ZIndex = 14, Parent = card })
				end
				label({ Text = it.name, Font = TITLE, Size = UDim2.new(1, -10, 0, 24), Position = UDim2.fromOffset(5, 132), StrokeT = 3, ZIndex = 14, Parent = card })
				local info = it.desc
				if it.cash then
					info = "+$" .. Config.format(math.max(it.minCash, income * it.cash))
				elseif it.strength then
					info = "+" .. Config.format(math.max(it.minStrength, strength * it.strength)) .. " 💪"
				end
				pill(card, info, { Size = UDim2.new(1, -16, 0, 30), Position = UDim2.fromOffset(8, 158) })
				priceButton(card, it, owned, { Size = UDim2.new(1, -16, 0, 40), Position = UDim2.new(0, 8, 1, -46) })
			end
		end
	end

	buy = function(it)
		local ok, extra = StoreFn:InvokeServer(it.id)
		if ok == "prompt" then
			if it.kind == "pass" then
				MarketplaceService:PromptGamePassPurchase(player, extra)
			else
				MarketplaceService:PromptProductPurchase(player, extra)
			end
		elseif not ok and extra == "soon" then
			showMessage("Coming soon!")
		end
	end

	storeBtn.Activated:Connect(function()
		if storePanel.Visible then
			storePanel.Visible = false
			return
		end
		for _, o in ipairs(others) do
			o.Visible = false
		end
		render()
		storePanel.Visible = true
	end)
	player:GetAttributeChangedSignal("Passes"):Connect(function()
		if storePanel.Visible then
			render()
		end
	end)


	------------------------------------------------------------ Animal Index
	-- every world's animals: found ones in color, the rest as black ??? shadows.
	-- Finding a whole world gives +10% money forever (Config.indexMult on the server).
	local indexBtn = sideButton("📖", "Index", Color3.fromRGB(60, 140, 255), -60)
	local indexPanel, indexList = panel("Animal Index")
	indexPanel:FindFirstChildOfClass("UISizeConstraint").MaxSize = Vector2.new(860, 680)
	new("UIListLayout", { Padding = UDim.new(0, 12), SortOrder = Enum.SortOrder.LayoutOrder, Parent = indexList })
	do -- purple header like a book
		local header = indexPanel:FindFirstChildWhichIsA("Frame")
		local g = header and header:FindFirstChildOfClass("UIGradient")
		if g then
			g.Color = ColorSequence.new(Color3.fromRGB(230, 80, 255), Color3.fromRGB(150, 40, 200))
			for _, f in ipairs(header:GetChildren()) do
				if f:IsA("Frame") then
					f.BackgroundColor3 = Color3.fromRGB(150, 40, 200)
				end
			end
		end
	end
	local function renderIndex()
		for _, c in ipairs(indexList:GetChildren()) do
			if c:IsA("Frame") then
				c:Destroy()
			end
		end
		local z, g = zoo(), decode(player:GetAttribute("Giants"), {})
		local total, found = 0, 0
		for wi, w in ipairs(Config.indexWorlds()) do
			local done = Config.indexDone(w, z, g)
			total, found = total + #w.animals, found + done
			local cols = 4
			local rows = math.ceil(#w.animals / cols)
			local row = new("Frame", { Size = UDim2.new(1, -8, 0, rows * 136 + 54), BackgroundColor3 = Color3.fromRGB(34, 36, 52), LayoutOrder = wi, ZIndex = 12, Parent = indexList }, { corner(16) })
			-- the world card on the left
			local card = new("Frame", { Size = UDim2.new(0, 150, 1, -12), Position = UDim2.fromOffset(6, 6), BackgroundColor3 = WHITE, ZIndex = 13, Parent = row }, {
				corner(14), stroke(4, WHITE), new("UIGradient", { Rotation = 90, Color = ColorSequence.new(w.color:Lerp(WHITE, 0.35), w.color:Lerp(Color3.new(0, 0, 0), 0.2)) }),
			})
			label({ Text = w.name, Font = TITLE, Size = UDim2.new(1, -10, 0, 54), Position = UDim2.fromOffset(5, 8), TextWrapped = true, StrokeT = 3, ZIndex = 14, Parent = card })
			label({ Text = "(" .. math.floor(done / math.max(1, #w.animals) * 100 + 0.5) .. "%)", Font = TITLE, Size = UDim2.new(1, -10, 0, 40), AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 5, 1, -8), StrokeT = 3, ZIndex = 14, Parent = card })
			local grid = new("Frame", { Size = UDim2.new(1, -176, 0, rows * 136), Position = UDim2.fromOffset(166, 6), BackgroundTransparency = 1, ZIndex = 13, Parent = row }, {
				new("UIGridLayout", { CellSize = UDim2.new(1 / cols, -8, 0, 128), CellPadding = UDim2.fromOffset(8, 8), SortOrder = Enum.SortOrder.LayoutOrder }),
			})
			for ai, a in ipairs(w.animals) do
				local have = (z[a.id] or 0) > 0 or (g[a.id] or 0) > 0
				local rname, rc = Config.rarity(a)
				local cell = new("Frame", { BackgroundColor3 = WHITE, LayoutOrder = ai, ZIndex = 13, Parent = grid }, {
					corner(12), stroke(3, have and rc:Lerp(WHITE, 0.4) or Color3.fromRGB(20, 20, 30)), new("UIGradient", { Rotation = 90, Color = ColorSequence.new(rc:Lerp(WHITE, 0.45), rc:Lerp(Color3.new(0, 0, 0), 0.25)) }),
				})
				animalView(a.id, cell, { Size = UDim2.new(1, -8, 1, -44), Position = UDim2.fromOffset(4, 22), ZIndex = 14 }, not have)
				label({ Text = have and a.name or "???", Font = TITLE, Size = UDim2.new(1, -8, 0, 24), Position = UDim2.fromOffset(4, 2), StrokeT = 3, ZIndex = 15, Parent = cell })
				label({ Text = rname, Font = TITLE, Size = UDim2.new(1, -8, 0, 22), AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 4, 1, -3), StrokeT = 3, ZIndex = 15, Parent = cell })
			end
			-- progress bar and the reward for finishing this world
			local bar = new("Frame", { Size = UDim2.new(1, -300, 0, 30), Position = UDim2.new(0, 166, 1, -40), BackgroundColor3 = Color3.fromRGB(20, 20, 30), ZIndex = 13, Parent = row }, { corner(10) })
			new("Frame", { Size = UDim2.fromScale(done / math.max(1, #w.animals), 1), BackgroundColor3 = WHITE, ZIndex = 14, Parent = bar }, { corner(10), new("UIGradient", { Color = ColorSequence.new(Color3.fromRGB(220, 255, 40), Color3.fromRGB(110, 230, 20)) }) })
			label({ Text = done .. "/" .. #w.animals, Font = TITLE, Size = UDim2.fromScale(1, 1), StrokeT = 3, ZIndex = 15, Parent = bar })
			local complete = done == #w.animals and #w.animals > 0
			label({ Text = (complete and "✅ " or "🔒 ") .. "+10% money", Font = TITLE, Size = UDim2.fromOffset(130, 30), AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -8, 1, -40), TextColor3 = complete and Color3.fromRGB(125, 255, 138) or Color3.fromRGB(170, 170, 190), StrokeT = 2, ZIndex = 14, Parent = row })
		end
		-- total at the bottom
		local foot = new("Frame", { Size = UDim2.new(1, -8, 0, 56), BackgroundColor3 = Color3.fromRGB(30, 32, 48), LayoutOrder = 999, ZIndex = 12, Parent = indexList }, { corner(14), stroke(3, Color3.new(0, 0, 0)) })
		new("Frame", { Size = UDim2.fromScale(found / math.max(1, total), 1), BackgroundColor3 = Color3.fromRGB(60, 140, 255), BackgroundTransparency = 0.4, ZIndex = 13, Parent = foot }, { corner(14) })
		label({ Text = "📖 Unlocked: " .. found .. "/" .. total, Font = TITLE, Size = UDim2.new(1, -20, 1, -12), Position = UDim2.fromOffset(10, 6), StrokeT = 3, ZIndex = 14, Parent = foot })
	end
	indexPanel.Name = "IndexPanel"
	for _, o in ipairs(others) do
		o:GetPropertyChangedSignal("Visible"):Connect(function()
			if o.Visible then
				indexPanel.Visible = false
			end
		end)
	end
	storePanel:GetPropertyChangedSignal("Visible"):Connect(function()
		if storePanel.Visible then
			indexPanel.Visible = false
		end
	end)
	indexPanel:GetPropertyChangedSignal("Visible"):Connect(function()
		if indexPanel.Visible then
			storePanel.Visible = false
		end
	end)
	indexBtn.Activated:Connect(function()
		if indexPanel.Visible then
			indexPanel.Visible = false
			return
		end
		for _, o in ipairs(others) do
			o.Visible = false
		end
		storePanel.Visible = false
		renderIndex()
		indexPanel.Visible = true
	end)
	player:GetAttributeChangedSignal("Zoo"):Connect(function()
		if indexPanel.Visible then
			renderIndex()
		end
	end)

	-- what you just got
	local THANKS = {
		luck = "🍀 Luck boost on! Kick now!", money = "💰 Money boost on!", power = "💪 Power boost on! Kick far!",
		rare = "🥚 Your next kick hatches a RARE animal!", secret = "🔮 Your next kick hatches a SECRET animal!", giant = "🐲 Your next kick hatches a GIANT!",
	}
	Remotes:WaitForChild("StoreFx").OnClientEvent:Connect(function(id, hatched)
		local it = Config.STORE_BY_ID[id]
		if not it then
			return
		end
		storePanel.Visible = false
		if hatched then
			playHatch(hatched)
			return
		end
		showMessage(THANKS[it.boost or it.egg or ""] or ("Thanks! You got " .. it.name .. "!"))
	end)

	-- running potions: little timers under the money
	local chips = new("Frame", { Size = UDim2.fromOffset(150, 120), AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -14, 0.5, 0), BackgroundTransparency = 1, Parent = gui }, {
		new("UIListLayout", { Padding = UDim.new(0, 6), HorizontalAlignment = Enum.HorizontalAlignment.Right }),
	})
	local ICON = { luck = "🍀", money = "💰", power = "💪" }
	local chipFor = {}
	for _, kind in ipairs({ "luck", "money", "power" }) do
		local chip = new("Frame", { Size = UDim2.fromOffset(150, 34), BackgroundColor3 = Color3.fromRGB(44, 44, 54), Visible = false, Parent = chips }, { corner(12), stroke(3, Color3.new(0, 0, 0)) })
		chipFor[kind] = label({ Text = "", Size = UDim2.new(1, -12, 1, -8), Position = UDim2.fromOffset(6, 4), StrokeT = 2, Parent = chip })
	end
	task.spawn(function()
		while true do
			local now = workspace:GetServerTimeNow()
			for kind, lbl in pairs(chipFor) do
				local left = (player:GetAttribute("BoostEnd_" .. kind) or 0) - now
				lbl.Parent.Visible = left > 0
				if left > 0 then
					lbl.Text = string.format("%s x%s  %d:%02d", ICON[kind], tostring(player:GetAttribute("BoostMult_" .. kind) or 1), math.floor(left / 60), math.floor(left % 60))
				end
			end
			task.wait(0.5)
		end
	end)
end

------------------------------------------------------------ admin panel
local adminLuckLabel
local function adminSection(title, order, height)
	label({ Text = title, Font = TITLE, Size = UDim2.new(1, -8, 0, 30), TextXAlignment = Enum.TextXAlignment.Left, LayoutOrder = order, ZIndex = 12, Parent = adminList })
	local box = new("Frame", { Size = UDim2.new(1, -8, 0, height), BackgroundTransparency = 1, LayoutOrder = order + 1, ZIndex = 12, Parent = adminList })
	new("UIGridLayout", { CellSize = UDim2.fromOffset(122, 44), CellPadding = UDim2.fromOffset(8, 8), SortOrder = Enum.SortOrder.LayoutOrder, Parent = box })
	return box
end
local function adminButton(parent, text, color, fn)
	local b = new("TextButton", { Text = text, Font = FONT, TextScaled = true, TextColor3 = WHITE, BackgroundColor3 = color, ZIndex = 13, Parent = parent }, { corner(10), stroke(2, Color3.new(0, 0, 0)), new("UIPadding", { PaddingTop = UDim.new(0, 6), PaddingBottom = UDim.new(0, 6), PaddingLeft = UDim.new(0, 4), PaddingRight = UDim.new(0, 4) }) })
	b.Activated:Connect(fn)
	return b
end
local function buildAdmin()
	adminLuckLabel = label({ Text = "Luck: x1", Font = TITLE, Size = UDim2.new(1, -8, 0, 34), TextColor3 = Color3.fromRGB(120, 255, 80), LayoutOrder = 0, ZIndex = 12, Parent = adminList })
	local luck = adminSection("Raise my luck", 1, 52)
	for _, m in ipairs({ 1, 10, 100, 1000, 10000 }) do
		adminButton(luck, "x" .. m, Color3.fromRGB(60, 170, 90), function()
			AdminFn:InvokeServer("luck", m)
		end)
	end
	local rows = math.ceil((#Config.ANIMALS + 1) / 4)
	local nextBox = adminSection("My next kick catches...", 3, rows * 52)
	adminButton(nextBox, "Random", Color3.fromRGB(107, 115, 149), function()
		AdminFn:InvokeServer("next", nil)
		showMessage("Next kick: random animal")
	end)
	for _, a in ipairs(Config.ANIMALS) do
		adminButton(nextBox, a.name, animalColor(a.id), function()
			AdminFn:InvokeServer("next", a.id)
			showMessage("Next kick catches a " .. a.name .. "!")
			adminPanel.Visible = false
		end)
	end
	local give = adminSection("Give me an animal", 5, math.ceil(#Config.ANIMALS / 4) * 52)
	for _, a in ipairs(Config.ANIMALS) do
		adminButton(give, "+ " .. a.name, Color3.fromRGB(47, 107, 255), function()
			AdminFn:InvokeServer("give", a.id)
			showMessage("Added a " .. a.name .. " to your zoo")
		end)
	end
	local giantBox = adminSection("GIANT animals", 9, math.ceil((#Config.ANIMALS + 1) / 4) * 52)
	adminButton(giantBox, "Next = GIANT", Color3.fromRGB(255, 160, 20), function()
		AdminFn:InvokeServer("giantnext")
		showMessage("Your next kick catches a GIANT!")
		adminPanel.Visible = false
	end)
	for _, a in ipairs(Config.ANIMALS) do
		adminButton(giantBox, "Giant " .. a.name, Color3.fromRGB(200, 110, 20), function()
			AdminFn:InvokeServer("givegiant", a.id)
			showMessage("You got a GIANT " .. a.name .. "!")
		end)
	end
	local misc = adminSection("Other", 7, 52)
	adminButton(misc, "+$1M", Color3.fromRGB(68, 209, 107), function()
		AdminFn:InvokeServer("money")
	end)
	adminButton(misc, "+1000 💪", Color3.fromRGB(255, 140, 20), function()
		AdminFn:InvokeServer("strength")
	end)
	adminButton(misc, "Reset me", Color3.fromRGB(232, 51, 59), function()
		AdminFn:InvokeServer("reset")
	end)
end
local function refreshAdmin()
	adminBtn.Visible = player:GetAttribute("IsAdmin") == true
	if adminLuckLabel then
		local nxt = player:GetAttribute("ForceNext")
		adminLuckLabel.Text = "Luck: x" .. Config.format(player:GetAttribute("AdminLuck") or 1) .. (nxt and ("   Next: " .. Config.ANIMAL_BY_ID[nxt].name) or "")
	end
end
adminBtn.Activated:Connect(function()
	if not adminLuckLabel then
		buildAdmin()
	end
	upPanel.Visible = false
	zooPanel.Visible = false
	ballPanel.Visible = false
	adminPanel.Visible = not adminPanel.Visible
	refreshAdmin()
end)
player:GetAttributeChangedSignal("IsAdmin"):Connect(refreshAdmin)
player:GetAttributeChangedSignal("AdminLuck"):Connect(refreshAdmin)
player:GetAttributeChangedSignal("ForceNext"):Connect(refreshAdmin)

refreshAdmin()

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
		self.lastCF = cf
		table.clear(self.cfs)
		for i = 1, #self.parts do
			self.cfs[i] = cf * self.offsets[i]
		end
		workspace:BulkMoveTo(self.parts, self.cfs, Enum.BulkMoveMode.FireCFrameChanged)
	end
	-- the real ball models (KickZooBalls in ReplicatedStorage); the plain sphere is the fallback
	local templates = game:GetService("ReplicatedStorage"):FindFirstChild("KickZooBalls")
	ball.procedural = { table.unpack(parts) }
	ball.procOffsets = { table.unpack(offsets) }
	function ball:show(on)
		self.shown = on
		for _, p in ipairs(self.parts) do
			p.Transparency = on and (p:GetAttribute("T") or 0) or 1
		end
		for _, e in ipairs(self.effects or {}) do
			e.Enabled = on
		end
		self.trail.Enabled = on and self.flying == true
	end
	-- paint the ball like one of the balls from the BALLS shop
	function ball:skin(id)
		local b = Config.BALL_BY_ID[id or "classic"] or Config.BALLS[1]
		if self.skinModel then
			self.skinModel:Destroy()
			self.skinModel = nil
		end
		local tpl = templates and templates:FindFirstChild(b.id)
		if tpl then
			local m = tpl:Clone()
			local pivot = m:GetPivot()
			-- the plain sphere stays visible under the skin: if a skin's mesh does not load, you still see a ball
			self.parts, self.offsets, self.effects = { main }, { CFrame.new() }, {}
			main:SetAttribute("T", 0)
			for _, d in ipairs(m:GetDescendants()) do
				if d:IsA("BasePart") then
					d.Anchored, d.CanCollide, d.CanQuery, d.CanTouch, d.CastShadow = true, false, false, false, false
					d:SetAttribute("T", d.Transparency)
					table.insert(self.parts, d)
					table.insert(self.offsets, pivot:ToObjectSpace(d.CFrame))
				elseif d:IsA("ParticleEmitter") or d:IsA("Fire") or d:IsA("Light") then
					table.insert(self.effects, d)
				end
			end
			m.Parent = self.model
			self.skinModel = m
			for _, p in ipairs(self.procedural) do
				if p ~= main then
					p.Transparency = 1
				end
			end
		else
			self.parts, self.offsets, self.effects = self.procedural, self.procOffsets, {}
			main:SetAttribute("T", nil)
			for i, p in ipairs(self.parts) do
				p.Color = (i == 1) and b.color or b.accent
				p.Material = b.neon and Enum.Material.Neon or Enum.Material.SmoothPlastic
			end
		end
		self.trail.Color = ColorSequence.new(b.color, b.accent)
		self.glow.Enabled = b.neon == true and not tpl
		self.glow.Color = b.color
		if self.lastCF then
			self:place(self.lastCF)
		end
		self:show(self.shown ~= false)
	end
	local a0 = new("Attachment", { Position = Vector3.new(0, 0.6, 0), Parent = main })
	local a1 = new("Attachment", { Position = Vector3.new(0, -0.6, 0), Parent = main })
	ball.trail = new("Trail", { Attachment0 = a0, Attachment1 = a1, Lifetime = 0.45, LightEmission = 0.6, Transparency = NumberSequence.new(0.2, 1), WidthScale = NumberSequence.new(1, 0.1), Enabled = false, Parent = main })
	ball.glow = new("PointLight", { Range = 10, Brightness = 2, Enabled = false, Parent = main })
	return ball
end

local myBall = makeBall()
myBall:skin(player:GetAttribute("Ball"))
player:GetAttributeChangedSignal("Ball"):Connect(function()
	myBall:skin(player:GetAttribute("Ball"))
end)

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
local PEN_MIN, PEN_MAX = atBase(Config.BASE_PEN_MIN), atBase(Config.BASE_PEN_MAX)
local function buildPenFence()
	local wood, wood2 = Color3.fromRGB(210, 108, 46), Color3.fromRGB(150, 62, 24)
	local function brickPart(size, cf, color)
		local p = new("Part", { Size = size, CFrame = cf, Color = color, Anchored = true, Material = Enum.Material.Plastic, TopSurface = Enum.SurfaceType.Studs, BottomSurface = Enum.SurfaceType.Inlet, Parent = penFolder })
		return p
	end
	local function fenceLine(a, b)
		local d = b - a
		local n = math.floor(d.Magnitude / 4 + 0.5)
		for i = 0, n do
			local pos = a + d * (i / n)
			brickPart(Vector3.new(1.2, 4.4, 1.2), CFrame.new(pos + Vector3.new(0, 2.2, 0)), wood2)
		end
		for _, y in ipairs({ 1.6, 3.3 }) do
			local mid = a + d / 2 + Vector3.new(0, y, 0)
			brickPart(Vector3.new(0.6, 0.8, d.Magnitude), CFrame.lookAt(mid, mid + d), wood)
		end
	end
	local p0 = atBase(Config.BASE_PEN_MIN - Vector3.new(2, 0, 2))
	local p1 = atBase(Config.BASE_PEN_MAX + Vector3.new(2, 0, 2))
	fenceLine(Vector3.new(p0.X, 0, p0.Z), Vector3.new(p1.X, 0, p0.Z))
	fenceLine(Vector3.new(p0.X, 0, p1.Z), Vector3.new(p1.X, 0, p1.Z))
	fenceLine(Vector3.new(p1.X, 0, p0.Z), Vector3.new(p1.X, 0, p1.Z))
	local sign = brickPart(Vector3.new(12, 3.4, 0.6), CFrame.new((p0.X + p1.X) / 2, 6, p0.Z), Color3.fromRGB(40, 40, 52))
	local sg = new("SurfaceGui", { Face = Enum.NormalId.Back, Parent = sign })
	label({ Text = "MY ZOO", Font = Enum.Font.LuckiestGuy, Size = UDim2.fromScale(1, 1), Parent = sg })
	local sg2 = new("SurfaceGui", { Face = Enum.NormalId.Front, Parent = sign })
	label({ Text = "MY ZOO", Font = Enum.Font.LuckiestGuy, Size = UDim2.fromScale(1, 1), Parent = sg2 })
end
buildPenFence()

local function refreshPen()
	local z = zoo()
	local held = pets()
	local i = 0
	local ref = Config.eggRef(z, decode(player:GetAttribute("Giants"), {}))
	-- name in its rarity color and the money it makes, like a little sign above every animal
	local function tag(a, prefix, n, mult)
		local _, rc = Config.rarity(a)
		local inc = select(2, Config.statsFor(a, ref)) * (mult or 1)
		return string.format('<font color="#%s">%s%s</font>\n<font color="#7DFF8A">$%s/s</font>', rc:ToHex(), prefix, a.name .. (n > 1 and (" x" .. n) or ""), Config.format(inc * n))
	end
	for _, a in ipairs(Config.ANIMALS) do
		local n = (z[a.id] or 0) - countIn(held, a.id)
		local entry = pen[a.id]
		if n > 0 then
			if not entry then
				local rig = BlockRig.new(ModelData.animals[a.id], penFolder, a.id)
				rig:play("Idle")
				local bb = new("BillboardGui", { Size = UDim2.fromOffset(150, 52), StudsOffsetWorldSpace = Vector3.new(0, 7, 0), AlwaysOnTop = false, MaxDistance = 120, Adornee = rig.parts[1], Parent = rig.model })
				local prompt = new("ProximityPrompt", { ActionText = "Pick up", ObjectText = a.name, KeyboardKeyCode = Enum.KeyCode.R, HoldDuration = 0, MaxActivationDistance = 10, RequiresLineOfSight = false, Parent = rig.parts[1] })
				prompt.Triggered:Connect(function()
					local ok, why = CarryFn:InvokeServer(a.id)
					if not ok and why == "full" then
						showMessage("Your hands are full! Buy more Pet Slots")
					end
				end)
				entry = { rig = rig, text = label({ Text = "", RichText = true, Font = TITLE, Size = UDim2.fromScale(1, 1), Parent = bb }) }
				pen[a.id] = entry
			end
			if not entry.pos then
				entry.pos = PEN_MIN:Lerp(PEN_MAX, math.random()) * Vector3.new(1, 0, 0) + Vector3.new(0, 0, PEN_MIN.Z + math.random() * (PEN_MAX.Z - PEN_MIN.Z))
				entry.wait = math.random() * 2
				entry.yaw = math.random() * math.pi * 2
				entry.rig:setCFrame(CFrame.new(entry.pos) * CFrame.Angles(0, entry.yaw, 0))
			end
			entry.text.Text = tag(a, "", n)
			i = i + 1
		elseif entry then
			entry.rig:destroy()
			pen[a.id] = nil
		end
	end
	-- GIANTS live in the pen too (except the one that follows you)
	local giants = decode(player:GetAttribute("Giants"), {})
	local guardId = player:GetAttribute("Giant")
	for _, a in ipairs(Config.ANIMALS) do
		local key = "G_" .. a.id
		local n = (giants[a.id] or 0) - ((guardId == a.id) and 1 or 0)
		local entry = pen[key]
		if n > 0 then
			if not entry then
				local scale = Config.PEN_GIANT_SCALE
				local rig = BlockRig.new(ModelData.animals[a.id], penFolder, "Giant_" .. a.id, { scale = scale })
				rig:play("Idle")
				local bb = new("BillboardGui", { Size = UDim2.fromOffset(220, 60), StudsOffsetWorldSpace = Vector3.new(0, 6 + 4 * scale, 0), MaxDistance = 160, Adornee = rig.parts[1], Parent = rig.model })
				local prompt = new("ProximityPrompt", { ActionText = "Follow me", ObjectText = "GIANT " .. a.name, KeyboardKeyCode = Enum.KeyCode.R, HoldDuration = 0, MaxActivationDistance = 16, RequiresLineOfSight = false, Parent = rig.parts[1] })
				prompt.Triggered:Connect(function()
					Remotes.Guard:InvokeServer(a.id)
				end)
				entry = { rig = rig, giant = true, margin = 5, text = label({ Text = "", RichText = true, Font = TITLE, Size = UDim2.fromScale(1, 1), Parent = bb }) }
				pen[key] = entry
			end
			if not entry.pos then
				local c = (PEN_MIN + PEN_MAX) / 2
				entry.pos = Vector3.new(c.X, 0, c.Z + (math.random() - 0.5) * 10)
				entry.wait = math.random() * 2
				entry.yaw = math.random() * math.pi * 2
				entry.rig:setCFrame(CFrame.new(entry.pos) * CFrame.Angles(0, entry.yaw, 0))
			end
			entry.text.Text = tag(a, "GIANT ", n, Config.GIANT_INCOME)
		elseif entry then
			entry.rig:destroy()
			pen[key] = nil
		end
	end
end
do
	local function onGiantsChanged()
		refreshPen()
		if zooPanel.Visible then
			renderZoo()
		end
	end
	player:GetAttributeChangedSignal("Giants"):Connect(onGiantsChanged)
	player:GetAttributeChangedSignal("Giant"):Connect(onGiantsChanged)
end

----------------------------------------------------------- carried animals
-- every player's carried animals ride on their head, stacked up
local carried = {}

local function rigHeight(data, scale)
	local top = 0
	for _, p in ipairs(data.parts) do
		top = math.max(top, p.cf[2] + p.s[2] / 2)
	end
	return top * scale
end

local function updateCarried(plr)
	local list = petsOf(plr)
	local key = table.concat(list, ",")
	local e = carried[plr]
	if e and e.key == key then
		return
	end
	if e then
		for _, r in ipairs(e.rigs) do
			r.rig:destroy()
		end
	end
	e = { key = key, rigs = {} }
	local y = 0
	for _, id in ipairs(list) do
		local data = ModelData.animals[id]
		if data then
			local rig = BlockRig.new(data, fx, "Carried_" .. id, { scale = Config.PET_SCALE })
			rig:play("Idle")
			table.insert(e.rigs, { rig = rig, y = y })
			y = y + rigHeight(data, Config.PET_SCALE) * 0.92
		end
	end
	carried[plr] = e
end

-- each player's best GIANT walks next to them like a bodyguard
local guards = {}
local function stepGuards(dt)
	for _, plr in ipairs(Players:GetPlayers()) do
		local id = plr:GetAttribute("Giant")
		local g = guards[plr]
		if g and g.id ~= id then
			g.rig:destroy()
			guards[plr] = nil
			g = nil
		end
		local char = plr.Character
		local hrp = char and char:FindFirstChild("HumanoidRootPart")
		local hum = char and char:FindFirstChildOfClass("Humanoid")
		if id and ModelData.animals[id] and hrp and hum then
			if not g then
				g = { id = id, rig = BlockRig.new(ModelData.animals[id], fx, "Giant_" .. id, { scale = Config.GIANT_SCALE }), pos = hrp.Position, yaw = 0, t = 0 }
				g.rig:play("Idle")
				if plr == player then
					-- walk your giant home and leave it in your zoo pen
					local prompt = new("ProximityPrompt", { ActionText = "Put in my zoo", ObjectText = "GIANT " .. Config.ANIMAL_BY_ID[id].name, KeyboardKeyCode = Enum.KeyCode.G, HoldDuration = 0.3, MaxActivationDistance = 18, RequiresLineOfSight = false, Parent = g.rig.parts[1] })
					prompt.Triggered:Connect(function()
						Remotes.Guard:InvokeServer(nil)
						showMessage("Your GIANT is now in your zoo!")
					end)
				end
				guards[plr] = g
			end
			local groundY = hrp.Position.Y - hum.HipHeight - hrp.Size.Y / 2
			local goal = (hrp.CFrame * CFrame.new(7, 0, 5)).Position
			goal = Vector3.new(goal.X, groundY, goal.Z)
			local d = goal - g.pos
			local moving = d.Magnitude > 1.5
			g.pos = g.pos:Lerp(goal, 1 - 0.08 ^ dt)
			g.pos = Vector3.new(g.pos.X, groundY, g.pos.Z)
			if moving then
				g.t = g.t + dt * 8
				g.yaw = math.atan2(-d.X, -d.Z)
			else
				local look = hrp.CFrame.LookVector
				g.yaw = math.atan2(-look.X, -look.Z)
			end
			local hop = moving and math.abs(math.sin(g.t)) * 1.2 or 0
			g.rig:setCFrame(CFrame.new(g.pos + Vector3.new(0, hop, 0)) * CFrame.Angles(0, g.yaw, 0))
		elseif g then
			g.rig:setCFrame(CFrame.new(0, -500, 0))
		end
	end
	for plr, g in pairs(guards) do
		if not plr.Parent then
			g.rig:destroy()
			guards[plr] = nil
		end
	end
end

local function placeCarried()
	for plr, e in pairs(carried) do
		local char = plr.Character
		local head = char and char:FindFirstChild("Head")
		local hrp = char and char:FindFirstChild("HumanoidRootPart")
		if head and hrp then
			local _, yaw = hrp.CFrame:ToEulerAnglesYXZ()
			local base = CFrame.new(head.Position + Vector3.new(0, head.Size.Y / 2, 0)) * CFrame.Angles(0, yaw, 0)
			for _, r in ipairs(e.rigs) do
				r.rig:setCFrame(base * CFrame.new(0, r.y, 0))
			end
		else
			for _, r in ipairs(e.rigs) do
				r.rig:setCFrame(CFrame.new(0, -500, 0))
			end
		end
	end
end

local function watchPlayer(plr)
	plr:GetAttributeChangedSignal("Pets"):Connect(function()
		updateCarried(plr)
	end)
	updateCarried(plr)
end
for _, plr in ipairs(Players:GetPlayers()) do
	watchPlayer(plr)
end
Players.PlayerAdded:Connect(watchPlayer)
Players.PlayerRemoving:Connect(function(plr)
	local e = carried[plr]
	if e then
		for _, r in ipairs(e.rigs) do
			r.rig:destroy()
		end
		carried[plr] = nil
	end
end)

dropBtn.Activated:Connect(function()
	DropFn:InvokeServer(nil)
end)

local function refreshCarry()
	local list = pets()
	local fx2 = Config.petEffects(Config.wornPets(list, player:GetAttribute("Giant"), zoo(), decode(player:GetAttribute("Giants"), {})))
	carryLabel.Text = "Carrying " .. #list .. "/" .. Config.carrySlots(level("slots") + Config.extraSlots(decode(player:GetAttribute("Passes"), {})))
	powerLabel.Text = string.format("Kick power x%.2f", fx2.mult)
	local names = {}
	for id in pairs(fx2.abilities) do
		table.insert(names, Config.ABILITIES[id].name)
	end
	table.sort(names)
	abilityLabel.Text = #names > 0 and table.concat(names, ", ") or (#list == 0 and not player:GetAttribute("Giant") and "Pick up animals in your zoo!" or "No special power")
	dropBtn.Visible = #list > 0
	perfectBox.Size = UDim2.new(1, 6, 1 - Config.perfectAt(fx2.abilities), 0)
end

----------------------------------------------------------------- flights
local flights = {}
local camMode = "player"    -- player | follow | return
local camTarget = nil
local camReturnT = 0

local function spawnAnimal(id, pos, lifetime, scale)
	local rig = BlockRig.new(ModelData.animals[id], fx, id, { scale = scale })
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
	popNew.Text = result.isNew and "" or ("You have " .. (result.count or 1))
	newBadge.Visible = result.isNew == true
	popEarn.Text = "+$" .. Config.format(a.income * (result.gained or 1)) .. "/s" .. ((result.gained or 1) > 1 and "  (x2 Rainbow!)" or "")
	popup.Visible = true
end

-- start a ball flight for any kicker
local setBars -- defined below
local function launch(ball, startCF, result, mine)
	local land = Vector3.new(result.landX, Config.FIELD_Y + 1, Config.KICK_LINE_Z - result.dist)
	ball.flying = true
	ball.trail.Enabled = true
	local f = {
		ball = ball, mine = mine, result = result, t = 0, spin = 0,
		start = startCF.Position, land = land,
		dur = Config.flightTime(result.dist),
		h = 4 + result.dist * 0.22,
		speed = 1.5 + result.dist / 120,
	}
	if result.perfect then
		-- a PERFECT kick sets the ball on fire: big flames at the start that calm down in the air
		local fp = Instance.new("Part")
		fp.Name = "PerfectFire"
		fp.Anchored, fp.CanCollide, fp.CanQuery, fp.CanTouch = true, false, false, false
		fp.Transparency = 1
		fp.Size = Vector3.new(1, 1, 1)
		fp.CFrame = startCF
		local fire = Instance.new("Fire")
		fire.Size, fire.Heat = 14, 20
		fire.Color, fire.SecondaryColor = Color3.fromRGB(255, 120, 20), Color3.fromRGB(255, 230, 80)
		fire.Parent = fp
		local pe = Instance.new("ParticleEmitter")
		pe.Texture = "rbxasset://textures/particles/fire_main.dds"
		pe.Color = ColorSequence.new(Color3.fromRGB(255, 220, 90), Color3.fromRGB(255, 70, 20))
		pe.LightEmission = 1
		pe.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 4), NumberSequenceKeypoint.new(1, 0) })
		pe.Transparency = NumberSequence.new(0.1, 1)
		pe.Lifetime = NumberRange.new(0.35, 0.6)
		pe.Rate = 90
		pe.Speed = NumberRange.new(1, 3)
		pe.SpreadAngle = Vector2.new(180, 180)
		pe.Parent = fp
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Brightness = Color3.fromRGB(255, 150, 50), 18, 3
		light.Parent = fp
		fp.Parent = workspace
		f.fire = { part = fp, fire = fire, pe = pe, light = light }
	end
	table.insert(flights, f)
	if mine then
		camMode = "follow"
		camera.CameraType = Enum.CameraType.Scriptable
		distChip.Visible = true
		setBars(true)
		f.lastZone = nil
	end
end

local revealPos = nil
function setBars(on)
	if on then
		barTop.Visible = true
		barBottom.Visible = true
	else
		task.delay(0.4, function()
			if camMode == "player" or camMode == "return" then
				barTop.Visible = false
				barBottom.Visible = false
			end
		end)
	end
	TweenService:Create(barTop, TweenInfo.new(0.35), { Position = UDim2.fromScale(0, on and 0 or -0.1) }):Play()
	TweenService:Create(barBottom, TweenInfo.new(0.35), { Position = UDim2.fromScale(0, on and 0.9 or 1) }):Play()
end

local function sparkleAt(pos, color, seconds)
	local p = new("Part", { Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, Transparency = 1, Size = Vector3.new(6, 6, 6), CFrame = CFrame.new(pos + Vector3.new(0, 3, 0)), Parent = fx })
	new("ParticleEmitter", { Texture = "rbxasset://textures/particles/sparkles_main.dds", Color = ColorSequence.new(color), LightEmission = 1, Rate = 40, Lifetime = NumberRange.new(0.8, 1.4), Speed = NumberRange.new(3, 7), SpreadAngle = Vector2.new(180, 180), Size = NumberSequence.new(0.8), Parent = p })
	task.delay(seconds, function()
		p:Destroy()
	end)
end


------------------------------------------------------------- rare reveals
local shakeT = 0
-- every rare animal gets its own show: screens pop up, lights, explosions...
local EPIC = {
	piglet     = { tier = "RARE!",      color = Color3.fromRGB(255, 120, 170), words = { "OINK OINK!", "PIGGY BANK!" }, effect = "coins" },
	fox        = { tier = "EPIC!",      color = Color3.fromRGB(255, 140, 30),  words = { "SO SNEAKY!", "LUCKY TAIL!" }, effect = "swirl" },
	polar_bear = { tier = "LEGENDARY!", color = Color3.fromRGB(130, 220, 255), words = { "ICE COLD!", "FROZEN!" }, effect = "snow" },
	dragon     = { tier = "MYTHIC!",    color = Color3.fromRGB(255, 60, 40),   words = { "KABOOM!", "FIRE KICK!" }, effect = "boom" },
	unicorn    = { tier = "SECRET!!",   color = Color3.fromRGB(255, 120, 230), words = { "RAINBOW MAGIC!", "IMPOSSIBLE!" }, effect = "rainbow" },
	crystal_wolf = { tier = "RARE!",      color = Color3.fromRGB(80, 240, 230),  words = { "AWOOO!", "CRYSTAL CLAWS!" }, effect = "shards" },
	golem        = { tier = "EPIC!",      color = Color3.fromRGB(130, 200, 255), words = { "ROCK SOLID!", "EARTHQUAKE!" }, effect = "quake" },
	griffin      = { tier = "EPIC!",      color = Color3.fromRGB(255, 215, 110), words = { "SKY KING!", "WINGS UP!" }, effect = "swirl" },
	thunderbird  = { tier = "LEGENDARY!", color = Color3.fromRGB(255, 250, 120), words = { "ZAP ZAP!", "THUNDER!" }, effect = "lightning" },
	shark        = { tier = "EPIC!",      color = Color3.fromRGB(70, 170, 255),  words = { "CHOMP!", "SPLASH!" }, effect = "splash" },
	kraken       = { tier = "MYTHIC!",    color = Color3.fromRGB(190, 70, 255),  words = { "RELEASE IT!", "EIGHT ARMS!" }, effect = "tentacles" },
	sun_tiger    = { tier = "LEGENDARY!", color = Color3.fromRGB(255, 170, 40),  words = { "ROAR!", "SUN POWER!" }, effect = "sunburst" },
	phoenix      = { tier = "MYTHIC!!",   color = Color3.fromRGB(255, 110, 30),  words = { "REBORN IN FIRE!", "PHOENIX!" }, effect = "phoenix" },
	void_cat     = { tier = "SECRET!!",   color = Color3.fromRGB(160, 70, 255),  words = { "MEOW...?", "FROM THE VOID!" }, effect = "void" },
	camel        = { tier = "RARE!",      color = Color3.fromRGB(240, 190, 100), words = { "TWO HUMPS!", "DESERT KING!" }, effect = "coins" },
	lava_rhino   = { tier = "LEGENDARY!", color = Color3.fromRGB(255, 100, 30),  words = { "STAMPEDE!", "LAVA HORN!" }, effect = "boom" },
	astro_owl    = { tier = "EPIC!",      color = Color3.fromRGB(150, 130, 255), words = { "HOOT HOOT!", "TO THE STARS!" }, effect = "swirl" },
	crystal_deer = { tier = "EPIC!",      color = Color3.fromRGB(90, 240, 255),  words = { "SPARKLE!", "CRYSTAL ANTLERS!" }, effect = "shards" },
	sun_beetle   = { tier = "LEGENDARY!", color = Color3.fromRGB(255, 200, 40),  words = { "GOLDEN SHELL!", "SUN POWER!" }, effect = "sunburst" },
	robo_dog     = { tier = "MYTHIC!",    color = Color3.fromRGB(40, 230, 255),  words = { "BEEP BOOP!", "WOOF.EXE!" }, effect = "rockets" },
	mecha_rex    = { tier = "ULTRA SECRET!!!", color = Color3.fromRGB(0, 230, 255), words = { "SYSTEM ONLINE!", "ROCKET STOMP!" }, effect = "rockets" },
}
local RAINBOW = { Color3.fromRGB(255, 70, 70), Color3.fromRGB(255, 160, 40), Color3.fromRGB(255, 230, 50), Color3.fromRGB(80, 230, 90), Color3.fromRGB(60, 170, 255), Color3.fromRGB(130, 90, 255), Color3.fromRGB(230, 90, 255) }
local epicGui = new("Frame", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 30, Parent = gui })
local epicFlash = new("Frame", { Size = UDim2.fromScale(1, 1), BackgroundColor3 = WHITE, BackgroundTransparency = 1, BorderSizePixel = 0, ZIndex = 30, Parent = epicGui })
local epicCC = new("ColorCorrectionEffect", { Name = "KickZooEpic", Parent = Lighting })
local epicSpin = 0

local function screenFlash(color, from)
	epicFlash.BackgroundColor3 = color
	epicFlash.BackgroundTransparency = from or 0.1
	TweenService:Create(epicFlash, TweenInfo.new(0.6), { BackgroundTransparency = 1 }):Play()
end

-- a big tilted card that bounces in from a side of the screen
local function popCard(text, color, pos, rot, delay, life, size)
	task.delay(delay, function()
		local card = new("TextLabel", { Text = text, Font = Enum.Font.LuckiestGuy, TextScaled = true, TextColor3 = WHITE, BackgroundColor3 = color, Size = UDim2.fromOffset(10, 10), AnchorPoint = Vector2.new(0.5, 0.5), Position = pos, Rotation = rot, ZIndex = 32, Parent = epicGui }, { corner(16), stroke(5, Color3.new(0, 0, 0)), new("UIPadding", { PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 8), PaddingLeft = UDim.new(0, 12), PaddingRight = UDim.new(0, 12) }), new("UIGradient", { Rotation = 90, Color = ColorSequence.new(color:Lerp(WHITE, 0.35), color) }) })
		new("UIStroke", { Thickness = 3, Color = Color3.new(0, 0, 0), ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual, Parent = card })
		TweenService:Create(card, TweenInfo.new(0.45, Enum.EasingStyle.Back), { Size = size or UDim2.fromOffset(360, 80) }):Play()
		task.delay(life, function()
			TweenService:Create(card, TweenInfo.new(0.25), { Size = UDim2.fromOffset(10, 10), Rotation = rot + 40 }):Play()
			task.wait(0.3)
			card:Destroy()
		end)
	end)
end

local function fxPart(props)
	props.Anchored = true
	props.CanCollide = false
	props.CanQuery = false
	props.CanTouch = false
	props.Parent = fx
	return new("Part", props)
end

local function beam(pos, color, delay, life)
	task.delay(delay, function()
		local b = fxPart({ Shape = Enum.PartType.Cylinder, Material = Enum.Material.Neon, Color = color, Size = Vector3.new(1, 1, 1), Transparency = 0.25, CFrame = CFrame.new(pos + Vector3.new(0, 40, 0)) * CFrame.Angles(0, 0, math.pi / 2) })
		new("PointLight", { Color = color, Range = 40, Brightness = 4, Parent = b })
		TweenService:Create(b, TweenInfo.new(0.4, Enum.EasingStyle.Back), { Size = Vector3.new(80, 6, 6) }):Play()
		task.delay(life, function()
			TweenService:Create(b, TweenInfo.new(0.5), { Size = Vector3.new(80, 0.2, 0.2), Transparency = 1 }):Play()
			task.wait(0.5)
			b:Destroy()
		end)
	end)
end

local function playEffect(kind, pos, color)
	if kind == "coins" then
		-- gold coins rain down around the piglet
		for i = 1, 36 do
			task.delay(i * 0.05, function()
				local start = pos + Vector3.new(math.random(-14, 14), 30 + math.random() * 10, math.random(-10, 10))
				local coin = fxPart({ Shape = Enum.PartType.Cylinder, Material = Enum.Material.Neon, Color = Color3.fromRGB(255, 205, 40), Size = Vector3.new(0.4, 2, 2), CFrame = CFrame.new(start) })
				TweenService:Create(coin, TweenInfo.new(1.1, Enum.EasingStyle.Bounce), { CFrame = CFrame.new(start.X, pos.Y + 1, start.Z) * CFrame.Angles(math.random() * 6, math.random() * 6, 0) }):Play()
				task.delay(3.5, function()
					coin:Destroy()
				end)
			end)
		end
	elseif kind == "swirl" then
		-- a tornado of orange cubes spins around the fox
		local cubes = {}
		for i = 1, 18 do
			cubes[i] = fxPart({ Material = Enum.Material.Neon, Color = (i % 2 == 0) and color or Color3.fromRGB(255, 230, 120), Size = Vector3.new(1.2, 1.2, 1.2) })
		end
		local t0 = os.clock()
		local conn
		conn = RunService.RenderStepped:Connect(function()
			local t = os.clock() - t0
			for i, c in ipairs(cubes) do
				local a = t * 4 + i * (math.pi * 2 / #cubes)
				local r = 6 + math.sin(t * 2 + i) * 1.5
				c.CFrame = CFrame.new(pos + Vector3.new(math.cos(a) * r, (i / #cubes) * 12 + t * 2, math.sin(a) * r)) * CFrame.Angles(t * 3, t * 2, 0)
			end
			if t > 4.5 then
				conn:Disconnect()
				for _, c in ipairs(cubes) do
					c:Destroy()
				end
			end
		end)
		sparkleAt(pos, color, 4)
	elseif kind == "snow" then
		-- ice pillars burst out of the ground, snowstorm and frozen screen
		for i = 1, 10 do
			local a = i / 10 * math.pi * 2
			local p0 = pos + Vector3.new(math.cos(a) * 11, -6, math.sin(a) * 11)
			local ice = fxPart({ Material = Enum.Material.Neon, Color = Color3.fromRGB(170, 235, 255), Transparency = 0.15, Size = Vector3.new(2.4, 12, 2.4), CFrame = CFrame.new(p0) * CFrame.Angles(math.random() * 0.4 - 0.2, a, math.random() * 0.4 - 0.2) })
			TweenService:Create(ice, TweenInfo.new(0.35, Enum.EasingStyle.Back), { CFrame = ice.CFrame + Vector3.new(0, 10, 0) }):Play()
			task.delay(4.5, function()
				ice:Destroy()
			end)
		end
		local storm = fxPart({ Transparency = 1, Size = Vector3.new(40, 1, 40), CFrame = CFrame.new(pos + Vector3.new(0, 25, 0)) })
		new("ParticleEmitter", { Texture = "rbxasset://textures/particles/sparkles_main.dds", Color = ColorSequence.new(WHITE), Rate = 160, Lifetime = NumberRange.new(2, 3), Speed = NumberRange.new(8, 14), EmissionDirection = Enum.NormalId.Bottom, SpreadAngle = Vector2.new(25, 25), Size = NumberSequence.new(0.6), Parent = storm })
		task.delay(4.5, function()
			storm:Destroy()
		end)
		epicCC.TintColor = Color3.fromRGB(190, 230, 255)
		TweenService:Create(epicCC, TweenInfo.new(4), { TintColor = WHITE }):Play()
	elseif kind == "boom" then
		-- a ring of explosions and fire around the dragon
		for i = 1, 8 do
			task.delay(i * 0.22, function()
				local a = i / 8 * math.pi * 2
				local e = new("Explosion", { Position = pos + Vector3.new(math.cos(a) * 12, 2, math.sin(a) * 12), BlastPressure = 0, BlastRadius = 8, DestroyJointRadiusPercent = 0, ExplosionType = Enum.ExplosionType.NoCraters })
				e.Parent = workspace
				shakeT = 0.3
				if i % 2 == 0 then
					screenFlash(Color3.fromRGB(255, 80, 30), 0.5)
				end
			end)
		end
		local f = fxPart({ Transparency = 1, Size = Vector3.new(14, 1, 14), CFrame = CFrame.new(pos) })
		new("ParticleEmitter", { Texture = "rbxasset://textures/particles/fire_main.dds", Color = ColorSequence.new(Color3.fromRGB(255, 160, 40), Color3.fromRGB(255, 40, 20)), LightEmission = 0.9, Rate = 60, Lifetime = NumberRange.new(0.8, 1.6), Speed = NumberRange.new(10, 18), Size = NumberSequence.new(4, 0.5), Parent = f })
		new("PointLight", { Color = Color3.fromRGB(255, 100, 30), Range = 40, Brightness = 5, Parent = f })
		task.delay(4.5, function()
			f:Destroy()
		end)
	elseif kind == "shards" then
		-- crystal shards shoot out of the ground in a ring and spin
		for i = 1, 14 do
			local a = i / 14 * math.pi * 2
			local col = (i % 3 == 0) and Color3.fromRGB(230, 120, 255) or color
			local sh = fxPart({ Material = Enum.Material.Neon, Color = col, Transparency = 0.1, Size = Vector3.new(1.6, 8, 1.6), CFrame = CFrame.new(pos + Vector3.new(math.cos(a) * 9, -6, math.sin(a) * 9)) * CFrame.Angles(math.cos(a) * 0.5, 0, math.sin(a) * 0.5) })
			TweenService:Create(sh, TweenInfo.new(0.4 + i * 0.03, Enum.EasingStyle.Back), { CFrame = sh.CFrame + Vector3.new(0, 9, 0) }):Play()
			task.delay(4.3, function()
				TweenService:Create(sh, TweenInfo.new(0.3), { Transparency = 1 }):Play()
				task.wait(0.3)
				sh:Destroy()
			end)
		end
		sparkleAt(pos, color, 4)
	elseif kind == "quake" then
		-- rocks burst up, the ground shakes hard
		for i = 1, 12 do
			task.delay(i * 0.12, function()
				shakeT = 0.4
				local rock = fxPart({ Material = Enum.Material.Slate, Color = Color3.fromRGB(110, 115, 130), Size = Vector3.new(3, 3, 3), CFrame = CFrame.new(pos + Vector3.new(math.random(-12, 12), 0, math.random(-12, 12))) })
				TweenService:Create(rock, TweenInfo.new(0.9, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { CFrame = rock.CFrame * CFrame.new(0, 14, 0) * CFrame.Angles(3, 2, 1) }):Play()
				task.delay(1.1, function()
					rock:Destroy()
				end)
			end)
		end
		screenFlash(color, 0.6)
	elseif kind == "lightning" then
		-- lightning bolts strike all around with white flashes
		for i = 1, 9 do
			task.delay(i * 0.35, function()
				local base = pos + Vector3.new(math.random(-16, 16), 0, math.random(-16, 16))
				local y = 60
				local parts = {}
				while y > 0 do
					local seg = fxPart({ Material = Enum.Material.Neon, Color = Color3.fromRGB(255, 255, 170), Size = Vector3.new(1, 9, 1), CFrame = CFrame.new(base + Vector3.new(math.random(-2, 2), y - 4.5, math.random(-2, 2))) * CFrame.Angles(math.random() * 0.8 - 0.4, 0, math.random() * 0.8 - 0.4) })
					table.insert(parts, seg)
					y = y - 8
				end
				new("PointLight", { Color = Color3.fromRGB(255, 255, 200), Range = 50, Brightness = 8, Parent = parts[#parts] })
				screenFlash(WHITE, 0.45)
				shakeT = 0.25
				task.delay(0.18, function()
					for _, sp in ipairs(parts) do
						sp:Destroy()
					end
				end)
			end)
		end
		epicCC.TintColor = Color3.fromRGB(170, 180, 255)
		TweenService:Create(epicCC, TweenInfo.new(4), { TintColor = WHITE }):Play()
	elseif kind == "splash" then
		-- water columns burst up in a circle
		for i = 1, 10 do
			local a = i / 10 * math.pi * 2
			local w = fxPart({ Material = Enum.Material.Glass, Color = Color3.fromRGB(80, 180, 255), Transparency = 0.3, Shape = Enum.PartType.Cylinder, Size = Vector3.new(1, 3, 3), CFrame = CFrame.new(pos + Vector3.new(math.cos(a) * 10, 0, math.sin(a) * 10)) * CFrame.Angles(0, 0, math.pi / 2) })
			TweenService:Create(w, TweenInfo.new(0.5, Enum.EasingStyle.Back), { Size = Vector3.new(26, 3, 3), CFrame = w.CFrame + Vector3.new(0, 13, 0) }):Play()
			task.delay(3.8, function()
				TweenService:Create(w, TweenInfo.new(0.5), { Size = Vector3.new(1, 3, 3), CFrame = w.CFrame - Vector3.new(0, 13, 0), Transparency = 1 }):Play()
				task.wait(0.5)
				w:Destroy()
			end)
		end
		epicCC.TintColor = Color3.fromRGB(170, 220, 255)
		TweenService:Create(epicCC, TweenInfo.new(4), { TintColor = WHITE }):Play()
	elseif kind == "tentacles" then
		-- giant purple tentacles rise out of the ground and wave
		local tents = {}
		for i = 1, 8 do
			local a = i / 8 * math.pi * 2
			local segs = {}
			for k = 1, 6 do
				segs[k] = fxPart({ Material = Enum.Material.SmoothPlastic, Color = (k % 2 == 0) and Color3.fromRGB(150, 50, 220) or Color3.fromRGB(190, 90, 255), Size = Vector3.new(3.2 - k * 0.35, 3.4, 3.2 - k * 0.35) })
			end
			tents[i] = { a = a, segs = segs }
		end
		local t0 = os.clock()
		local conn
		conn = RunService.RenderStepped:Connect(function()
			local t = os.clock() - t0
			local rise = math.min(1, t / 0.8) * (t > 4.2 and math.max(0, 1 - (t - 4.2) / 0.5) or 1)
			for i, tn in ipairs(tents) do
				local cf = CFrame.new(pos + Vector3.new(math.cos(tn.a) * 13, -18 + rise * 18, math.sin(tn.a) * 13))
				for k, sg in ipairs(tn.segs) do
					cf = cf * CFrame.Angles(math.sin(t * 3 + i + k * 0.6) * 0.25, 0, math.cos(t * 2.5 + i) * 0.2) * CFrame.new(0, 3.2, 0)
					sg.CFrame = cf
				end
			end
			if t > 4.8 then
				conn:Disconnect()
				for _, tn in ipairs(tents) do
					for _, sg in ipairs(tn.segs) do
						sg:Destroy()
					end
				end
			end
		end)
		shakeT = 0.8
		epicCC.TintColor = Color3.fromRGB(210, 170, 255)
		TweenService:Create(epicCC, TweenInfo.new(4.5), { TintColor = WHITE }):Play()
	elseif kind == "sunburst" then
		-- golden beams turn around the animal like sun rays
		for i = 1, 8 do
			local a = i / 8 * math.pi * 2
			beam(pos + Vector3.new(math.cos(a) * 12, 0, math.sin(a) * 12), (i % 2 == 0) and Color3.fromRGB(255, 220, 60) or Color3.fromRGB(255, 140, 30), i * 0.08, 4)
		end
		screenFlash(Color3.fromRGB(255, 220, 120), 0.2)
		sparkleAt(pos, Color3.fromRGB(255, 220, 80), 4)
	elseif kind == "phoenix" then
		-- a ring of fire, then a huge pillar of flame and burning sparks
		local ring = {}
		for i = 1, 16 do
			local a = i / 16 * math.pi * 2
			local f = fxPart({ Transparency = 1, Size = Vector3.new(2, 1, 2), CFrame = CFrame.new(pos + Vector3.new(math.cos(a) * 12, 0, math.sin(a) * 12)) })
			new("ParticleEmitter", { Texture = "rbxasset://textures/particles/fire_main.dds", Color = ColorSequence.new(Color3.fromRGB(255, 220, 80), Color3.fromRGB(255, 60, 20)), LightEmission = 1, Rate = 30, Lifetime = NumberRange.new(0.6, 1.2), Speed = NumberRange.new(4, 9), Size = NumberSequence.new(3, 0.4), Parent = f })
			ring[i] = f
		end
		task.delay(0.8, function()
			local pillar = fxPart({ Transparency = 1, Size = Vector3.new(8, 1, 8), CFrame = CFrame.new(pos) })
			new("ParticleEmitter", { Texture = "rbxasset://textures/particles/fire_main.dds", Color = ColorSequence.new(Color3.fromRGB(255, 240, 120), Color3.fromRGB(255, 80, 20)), LightEmission = 1, Rate = 120, Lifetime = NumberRange.new(1.5, 2.2), Speed = NumberRange.new(25, 40), SpreadAngle = Vector2.new(12, 12), Size = NumberSequence.new(6, 1), Parent = pillar })
			new("PointLight", { Color = Color3.fromRGB(255, 120, 30), Range = 60, Brightness = 8, Parent = pillar })
			screenFlash(Color3.fromRGB(255, 120, 30), 0.15)
			shakeT = 0.6
			task.delay(3.4, function()
				pillar:Destroy()
			end)
		end)
		task.delay(4.5, function()
			for _, f in ipairs(ring) do
				f:Destroy()
			end
		end)
		epicCC.TintColor = Color3.fromRGB(255, 200, 160)
		TweenService:Create(epicCC, TweenInfo.new(4.5), { TintColor = WHITE }):Play()
	elseif kind == "void" then
		-- everything goes dark, a purple portal opens, cubes get pulled in
		local tween = TweenService:Create(epicCC, TweenInfo.new(0.4), { Brightness = -0.35, TintColor = Color3.fromRGB(190, 150, 255) })
		tween:Play()
		local portal = fxPart({ Shape = Enum.PartType.Cylinder, Material = Enum.Material.Neon, Color = color, Transparency = 0.2, Size = Vector3.new(0.5, 1, 1), CFrame = CFrame.new(pos + Vector3.new(0, 10, 8)) * CFrame.Angles(0, math.pi / 2, 0) })
		new("PointLight", { Color = color, Range = 50, Brightness = 6, Parent = portal })
		TweenService:Create(portal, TweenInfo.new(0.7, Enum.EasingStyle.Back), { Size = Vector3.new(0.5, 22, 22) }):Play()
		for i = 1, 20 do
			task.delay(0.5 + i * 0.12, function()
				local start = pos + Vector3.new(math.random(-25, 25), math.random(0, 20), math.random(-25, 25))
				local c = fxPart({ Material = Enum.Material.Neon, Color = (i % 2 == 0) and color or Color3.fromRGB(0, 230, 255), Size = Vector3.new(1.4, 1.4, 1.4), CFrame = CFrame.new(start) })
				TweenService:Create(c, TweenInfo.new(0.8, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { CFrame = portal.CFrame, Size = Vector3.new(0.2, 0.2, 0.2) }):Play()
				task.delay(0.85, function()
					c:Destroy()
				end)
			end)
		end
		task.delay(4.2, function()
			TweenService:Create(portal, TweenInfo.new(0.4), { Size = Vector3.new(0.5, 1, 1), Transparency = 1 }):Play()
			TweenService:Create(epicCC, TweenInfo.new(0.6), { Brightness = 0, TintColor = WHITE }):Play()
			task.wait(0.5)
			portal:Destroy()
		end)
	elseif kind == "rockets" then
		-- rockets fly up and explode like fireworks, neon scan lines
		for i = 1, 10 do
			task.delay(i * 0.3, function()
				local start = pos + Vector3.new(math.random(-14, 14), 0, math.random(-14, 14))
				local rk = fxPart({ Material = Enum.Material.Neon, Color = (i % 2 == 0) and color or Color3.fromRGB(255, 80, 60), Size = Vector3.new(1, 3, 1), CFrame = CFrame.new(start) })
				new("ParticleEmitter", { Texture = "rbxasset://textures/particles/fire_main.dds", LightEmission = 1, Rate = 60, Lifetime = NumberRange.new(0.3, 0.5), Speed = NumberRange.new(2, 4), EmissionDirection = Enum.NormalId.Bottom, Size = NumberSequence.new(1.5, 0), Parent = rk })
				local top = start + Vector3.new(0, 35 + math.random() * 15, 0)
				TweenService:Create(rk, TweenInfo.new(0.7, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { CFrame = CFrame.new(top) }):Play()
				task.delay(0.7, function()
					rk:Destroy()
					local e = new("Explosion", { Position = top, BlastPressure = 0, BlastRadius = 6, DestroyJointRadiusPercent = 0, ExplosionType = Enum.ExplosionType.NoCraters })
					e.Parent = workspace
					sparkleAt(top - Vector3.new(0, 3, 0), (i % 2 == 0) and color or Color3.fromRGB(255, 230, 80), 1.2)
					shakeT = 0.2
				end)
			end)
		end
		task.spawn(function()
			for k = 1, 8 do
				epicCC.TintColor = (k % 2 == 0) and Color3.fromRGB(170, 255, 255) or WHITE
				task.wait(0.25)
			end
			epicCC.TintColor = WHITE
		end)
	elseif kind == "rainbow" then
		-- rainbow beams all around, stars, and the whole screen changes colour
		for i, c in ipairs(RAINBOW) do
			local a = i / #RAINBOW * math.pi * 2
			beam(pos + Vector3.new(math.cos(a) * 14, 0, math.sin(a) * 14), c, i * 0.12, 4.2)
		end
		sparkleAt(pos, WHITE, 4.5)
		task.spawn(function()
			for k = 1, 22 do
				epicCC.TintColor = RAINBOW[k % #RAINBOW + 1]:Lerp(WHITE, 0.55)
				task.wait(0.18)
			end
			TweenService:Create(epicCC, TweenInfo.new(0.5), { TintColor = WHITE }):Play()
		end)
	end
end

-- returns how long the show lasts
local function epicReveal(result, pos)
	local a = Config.ANIMAL_BY_ID[result.animal]
	local e = EPIC[result.animal]
	if result.giant then
		-- GIANT: the biggest show of all, with the animal's own effect on top
		local gold = Color3.fromRGB(255, 205, 40)
		screenFlash(gold, 0)
		shakeT = 1.2
		epicSpin = 0
		for i = 0, 3 do
			beam(pos + Vector3.new(math.cos(i * 1.57) * 10, 0, math.sin(i * 1.57) * 10), gold, i * 0.15, 5.4)
		end
		beam(pos, WHITE, 0, 5.6)
		playEffect(e and e.effect or "boom", pos, e and e.color or gold)
		task.delay(1.2, function()
			playEffect("boom", pos, gold)
		end)
		popCard("GIANT!!", gold, UDim2.fromScale(0.5, 0.2), -5, 0.1, 5.4, UDim2.fromOffset(520, 120))
		popCard("GIANT " .. string.upper(a.name), Color3.fromRGB(255, 120, 30), UDim2.fromScale(0.5, 0.36), 3, 0.7, 4.6, UDim2.fromOffset(460, 96))
		popCard("x" .. Config.GIANT_INCOME .. " MONEY!", Color3.fromRGB(68, 209, 107), UDim2.fromScale(0.2, 0.55), -12, 1.1, 4.0)
		popCard("BODYGUARD!", Color3.fromRGB(150, 60, 230), UDim2.fromScale(0.8, 0.58), 10, 1.4, 3.8)
		popCard("1 in " .. Config.format(math.floor(a.odds / Config.GIANT_CHANCE)), Color3.fromRGB(255, 200, 40), UDim2.fromScale(0.5, 0.86), 4, 1.8, 3.4, UDim2.fromOffset(300, 64))
		return 6.2
	end
	if not e then
		return nil
	end
	screenFlash(WHITE, 0)
	shakeT = 0.5
	epicSpin = 0
	beam(pos, e.color, 0, 4.6)
	playEffect(e.effect, pos, e.color)
	popCard(e.tier, e.color, UDim2.fromScale(0.5, 0.2), -6, 0.1, 4.6, UDim2.fromOffset(460, 100))
	popCard(e.words[1], e.color:Lerp(Color3.new(0, 0, 0), 0.2), UDim2.fromScale(0.2, 0.42), -14, 0.5, 3.8)
	popCard(e.words[2], e.color:Lerp(WHITE, 0.15), UDim2.fromScale(0.8, 0.46), 12, 0.8, 3.6)
	popCard("1 in " .. Config.format(result.odds), Color3.fromRGB(255, 200, 40), UDim2.fromScale(0.5, 0.86), 4, 1.2, 3.2, UDim2.fromOffset(260, 64))
	popCard(string.upper(a.name), e.color, UDim2.fromScale(0.5, 0.33), 3, 1.6, 3.0, UDim2.fromOffset(400, 90))
	return 5.2
end

local function onLanded(f)
	local result = f.result
	local animalPos = Vector3.new(f.land.X, Config.FIELD_Y, f.land.Z - 3)
	f.ball.flying = false
	f.ball.trail.Enabled = false
	if f.fire then
		f.fire.fire.Enabled, f.fire.pe.Enabled = false, false
		game:GetService("Debris"):AddItem(f.fire.part, 1)
		f.fire = nil
	end
	if f.mine then
		if result.giant then
			animalPos = animalPos + Vector3.new(0, 0, -6)
		end
		revealPos = animalPos
		camMode = "reveal"
		zoneBanner.Visible = false
		task.delay(0.3, function()
			f.ball:show(false)
		end)
		-- 1) a mystery crate shakes harder and harder...
		local a = Config.ANIMAL_BY_ID[result.animal]
		local glowColor = result.giant and Color3.fromRGB(255, 205, 40)
			or (a.odds >= 25 and Color3.fromRGB(255, 190, 40))
			or (a.odds >= 8 and Color3.fromRGB(190, 90, 255))
			or Color3.fromRGB(90, 190, 255)
		local crateSize = result.giant and 9 or 4.5
		local crate = fxPart({ Material = Enum.Material.Plastic, Color = Color3.fromRGB(255, 170, 40), Size = Vector3.new(crateSize, crateSize, crateSize), CFrame = CFrame.new(animalPos + Vector3.new(0, crateSize / 2, 0)) })
		BlockRig.studify(crate)
		local band = fxPart({ Material = Enum.Material.Neon, Color = glowColor, Size = Vector3.new(crateSize + 0.3, crateSize * 0.25, crateSize + 0.3), CFrame = crate.CFrame })
		local light = new("PointLight", { Color = glowColor, Range = 18, Brightness = 1, Parent = band })
		new("TextLabel", { Text = "?", Font = Enum.Font.LuckiestGuy, TextScaled = true, TextColor3 = WHITE, BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Parent = new("SurfaceGui", { Face = Enum.NormalId.Back, Parent = crate }) })
		new("TextLabel", { Text = "?", Font = Enum.Font.LuckiestGuy, TextScaled = true, TextColor3 = WHITE, BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Parent = new("SurfaceGui", { Face = Enum.NormalId.Front, Parent = crate }) })
		local SUSPENSE = 2.2
		local base = crate.CFrame
		local t0 = os.clock()
		local conn
		conn = RunService.RenderStepped:Connect(function()
			local t = os.clock() - t0
			local k = math.min(1, t / SUSPENSE)
			local amp = 0.04 + k * k * 0.32
			local hop = (k > 0.6) and math.abs(math.sin(t * 18)) * 0.6 * k or 0
			local cf = base * CFrame.new(0, hop, 0) * CFrame.Angles(math.sin(t * 31) * amp, math.sin(t * 23) * amp * 0.5, math.cos(t * 27) * amp)
			crate.CFrame = cf
			band.CFrame = cf
			light.Brightness = 1 + k * 5 + math.sin(t * 20) * k * 2
			if t >= SUSPENSE then
				conn:Disconnect()
			end
		end)
		-- the name card waits, covered by bricks
		showPopup(result)
		popName.Text = string.upper(a.name)
		oddsPill.Visible = false
		popNew.Visible = false
		popEarn.Visible = false
		newBadge.Visible = false
		for _, b in ipairs(nameCover:GetChildren()) do
			b.Position = b:GetAttribute("Home")
			b.BackgroundTransparency = 0
			b.Rotation = 0
		end
		nameCover.Visible = true
		task.delay(SUSPENSE, function()
			-- 2) ...and bursts open
			conn:Disconnect()
			screenFlash(glowColor, 0.2)
			shakeT = 0.3
			for i = 1, 10 do
				local dir = Vector3.new(math.random() - 0.5, math.random() * 0.8 + 0.3, math.random() - 0.5).Unit
				local bit = fxPart({ Material = Enum.Material.Plastic, Color = (i % 2 == 0) and Color3.fromRGB(255, 170, 40) or glowColor, Size = Vector3.new(1.4, 1.4, 1.4), CFrame = base })
				TweenService:Create(bit, TweenInfo.new(0.7, Enum.EasingStyle.Quad), { CFrame = base + dir * 12, Transparency = 1 }):Play()
				task.delay(0.8, function()
					bit:Destroy()
				end)
			end
			crate:Destroy()
			band:Destroy()
			sparkleAt(animalPos, glowColor, 2)
			-- giants and the rarest animals get a whole movie scene made in Blender
			local Cin = require(Shared:WaitForChild("Cinematic"))
			local cineName = (result.giant or a.odds >= 10) and Cin.forAnimal(result.animal, result.giant)
			if cineName then
				popup.Visible = false
				nameCover.Visible = false
				camMode = "cine"
				local e = EPIC[result.animal]
				local len = Cin.play(cineName, CFrame.new(animalPos) * CFrame.Angles(0, math.pi, 0), {
					animal = result.animal,
					scale = result.giant and 2.2 or 1,
					animalScale = result.giant and Config.GIANT_SCALE or 1,
					parent = fx,
					tier = result.giant and "GIANT  -  1 in " .. Config.format(math.floor(a.odds / Config.GIANT_CHANCE)) or ((e and e.tier or "RARE!") .. "  -  1 in " .. Config.format(result.odds)),
					title = (result.giant and "GIANT " or "") .. string.upper(a.name),
					color = result.giant and Color3.fromRGB(255, 205, 40) or (e and e.color) or glowColor,
					hooks = { flash = function(c) screenFlash(c, 0.15) end },
				})
				task.wait(len + 0.6)
				local lastCam = Cin.camera
				Cin.stop()
				Cin.camera = lastCam -- hold the last shot while the card shows
				-- then the usual card with the money it makes
				showPopup(result)
				popName.Text = string.upper(a.name)
				oddsPill.Visible = true
				popNew.Visible = true
				popEarn.Visible = true
				newBadge.Visible = result.isNew == true
				if result.isNew then
					zooDot.Visible = true
					AvatarAnim.play(player.Character, "Cheer")
				end
				spawnAnimal(result.animal, animalPos, 3, result.giant and Config.GIANT_SCALE or nil)
				task.wait(2.6)
				Cin.camera = nil
				popup.Visible = false
				setBars(false)
				camMode = "return"
				camReturnT = 0
				return
			end
			-- 3) the animal appears as a dark shadow and its colours fade in
			local rig = spawnAnimal(result.animal, animalPos, 11, result.giant and Config.GIANT_SCALE or nil)
			for _, part in ipairs(rig.parts or {}) do
				local c = part.Color
				part.Color = Color3.new(0.05, 0.05, 0.08)
				TweenService:Create(part, TweenInfo.new(1.0, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, 0.5), { Color = c }):Play()
			end
			-- 4) the bricks over the name fall away one by one
			for i, b in ipairs(nameCover:GetChildren()) do
				task.delay(0.6 + i * 0.12, function()
					TweenService:Create(b, TweenInfo.new(0.45, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = b.Position + UDim2.fromOffset(math.random(-30, 30), 120), Rotation = math.random(-60, 60), BackgroundTransparency = 1 }):Play()
				end)
			end
			task.delay(1.6, function()
				nameCover.Visible = false
				oddsPill.Visible = true
				popNew.Visible = true
				popEarn.Visible = true
				newBadge.Visible = result.isNew == true
				if result.isNew then
					zooDot.Visible = true
					AvatarAnim.play(player.Character, "Cheer")
				end
			end)
			-- 5) rare ones keep going with their own big show
			local showTime
			if result.giant or EPIC[result.animal] then
				task.wait(1.8)
				popup.Visible = false
				camMode = "epic"
				showTime = epicReveal(result, animalPos)
			end
			task.wait(showTime or 2.6)
			popup.Visible = false
			setBars(false)
			camMode = "return"
			camReturnT = 0
		end)
	else
		spawnAnimal(result.animal, animalPos, 7, result.giant and Config.GIANT_SCALE or nil)
		task.delay(0.7, function()
			f.ball.model:Destroy()
		end)
	end
end

------------------------------------------------------------------ kicking
local ready = true
local meterT, meterVal = 0, 0
local onTread = nil   -- the treadmill you are running on

local function inKickArea(pos)
	return Config.padAt(pos) ~= nil
end

-- the moment the foot hits the ball: shockwave, flash and a little camera shake
local IMPACT = { WeakKick = 0.35, Kick = 0.7, PowerKick = 1, FlipKick = 1.6 }
local function impactFx(pos, color, style)
	local k = IMPACT[style] or 1
	local ring = new("Part", { Shape = Enum.PartType.Cylinder, Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, Material = Enum.Material.Neon, Color = color, Size = Vector3.new(0.3, 2, 2), CFrame = CFrame.new(pos) * CFrame.Angles(0, 0, math.pi / 2), Transparency = 0.1, Parent = fx })
	TweenService:Create(ring, TweenInfo.new(0.45, Enum.EasingStyle.Quad), { Size = Vector3.new(0.3, 22 * k, 22 * k), Transparency = 1 }):Play()
	local burst = new("Part", { Shape = Enum.PartType.Ball, Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, Material = Enum.Material.Neon, Color = Color3.new(1, 1, 0.8), Size = Vector3.new(1, 1, 1), CFrame = CFrame.new(pos), Parent = fx })
	TweenService:Create(burst, TweenInfo.new(0.25), { Size = Vector3.new(7, 7, 7) * k, Transparency = 1 }):Play()
	sparkleAt(pos - Vector3.new(0, 3, 0), color, 0.6)
	task.delay(0.6, function()
		ring:Destroy()
		burst:Destroy()
	end)
	shakeT = 0.35 * k
	if style == "FlipKick" then
		screenFlash(Color3.fromRGB(255, 240, 160), 0.35)
		popCard("MAX KICK!", Color3.fromRGB(255, 120, 30), UDim2.fromScale(0.5, 0.3), -6, 0, 1.4, UDim2.fromOffset(380, 90))
	end
end

local function finishKick()
	myBall:show(true)
	ready = true
	meterT = 0
	kickBtn.BackgroundColor3 = Color3.fromRGB(255, 107, 26)
	kickBtn.Text = "KICK!"
end

local function tryKick()
	if not ready or gui.StorePanel.Visible or gui.IndexPanel.Visible or upPanel.Visible or zooPanel.Visible or ballPanel.Visible or adminPanel.Visible or onTread then
		return
	end
	local char = player.Character
	local hrp, hum = groundUnder(char)
	if not hrp or hum.Health <= 0 then
		return
	end
	local padIndex = Config.padAt(hrp.Position)
	if not padIndex then
		showMessage("Stand on an orange KICK PAD to kick!")
		return
	end
	ready = false
	hint.Visible = false
	kickBtn.BackgroundColor3 = Color3.fromRGB(138, 147, 184)
	kickBtn.Text = "..."
	local power = meterVal
	if power >= Config.perfectAt(Config.petEffects(Config.wornPets(pets(), player:GetAttribute("Giant"))).abilities) then
		flash(perfectLabel, 0.8)
	end

	-- step to the middle of the pad, face down the field and stand still
	local pad = Config.PADS[padIndex]
	hrp.CFrame = CFrame.new(pad.X, hrp.Position.Y, pad.Z)
	hrp.AssemblyLinearVelocity = Vector3.new()
	local oldJump = hum.JumpPower
	hum.WalkSpeed = 0
	hum.JumpPower = 0
	local style = Config.kickStyle(power, power >= Config.perfectAt(Config.petEffects(Config.wornPets(pets(), player:GetAttribute("Giant"))).abilities))
	local contact = AvatarAnim.contact(style)
	AvatarAnim.play(char, style)
	-- the ball pops up in front of you to meet the kick
	local ground = footBallCF(char)
	if ground then
		local t0 = os.clock()
		local conn
		local popStart = contact * 0.45
		conn = RunService.RenderStepped:Connect(function()
			local t = os.clock() - t0
			local k = math.clamp((t - popStart) / (contact - popStart), 0, 1)
			local foot = char:FindFirstChild("RightFoot")
			local goal = foot and (foot.Position + Vector3.new(0, 0, -1.2)) or ground.Position
			local pos = ground.Position:Lerp(goal, k) + Vector3.new(0, 5 * k * (1 - k), 0)
			myBall:place(CFrame.new(pos) * AvatarAnim.ballSpin(t * 3))
			if t >= contact then
				conn:Disconnect()
			end
		end)
	end

	local result
	task.spawn(function()
		local ok, res = pcall(function()
			return KickFn:InvokeServer(power)
		end)
		result = (ok and res) or false
	end)

	task.spawn(function()
		task.wait(contact)
		local foot = char:FindFirstChild("RightFoot")
		local startCF = foot and CFrame.new(foot.Position + Vector3.new(0, 0, -1.2)) or footBallCF(char) or CFrame.new(hrp.Position)
		local b = Config.BALL_BY_ID[player:GetAttribute("Ball") or "classic"] or Config.BALLS[1]
		impactFx(startCF.Position, b.neon and b.color or Color3.fromRGB(255, 214, 10), style)
		local t0 = os.clock()
		while result == nil and os.clock() - t0 < 6 do
			task.wait()
		end
		task.delay(0.7, function()
			if hum.Parent then
				hum.WalkSpeed = Config.walkSpeed(Config.wornPets(pets(), player:GetAttribute("Giant")))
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
	local style = result.style or "Kick"
	AvatarAnim.play(char, style)
	task.delay(AvatarAnim.contact(style), function()
		local foot = char:FindFirstChild("RightFoot")
		local startCF = foot and CFrame.new(foot.Position) or CFrame.new(result.fromX, 1, result.fromZ)
		local b = makeBall()
		b:skin(result.ball)
		launch(b, startCF, result, false)
	end)
end)

---------------------------------------------------------------- attributes
local function refreshMoney()
	moneyLabel.Text = "$" .. Config.format(player:GetAttribute("Money") or 0)
	rateLabel.Text = "+$" .. Config.format(player:GetAttribute("Income") or 0) .. "/s"
	if upPanel.Visible then
		renderUpgrades()
	end
	if ballPanel.Visible then
		renderBalls()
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

local function applySpeed()
	local hum = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if hum and ready and not onTread then
		hum.WalkSpeed = Config.walkSpeed(Config.wornPets(pets(), player:GetAttribute("Giant")))
	end
end

player:GetAttributeChangedSignal("Pets"):Connect(function()
	refreshPen()
	refreshCarry()
	applySpeed()
	if zooPanel.Visible then
		renderZoo()
	end
end)
player:GetAttributeChangedSignal("Up_slots"):Connect(refreshCarry)
player:GetAttributeChangedSignal("Giant"):Connect(refreshCarry)

local lastStrength = player:GetAttribute("Strength") or 0
local function refreshStrength()
	local s = player:GetAttribute("Strength") or 0
	strLabel.Text = Config.format(s)
	if s > lastStrength and onTread then
		local head = player.Character and player.Character:FindFirstChild("Head")
		if head then
			local bb = new("BillboardGui", { Size = UDim2.fromOffset(160, 40), StudsOffsetWorldSpace = Vector3.new(math.random() * 2 - 1, 2, 0), AlwaysOnTop = true, Adornee = head, Parent = gui })
			local l = label({ Text = "+" .. Config.format(s - lastStrength) .. " 💪", Font = Enum.Font.LuckiestGuy, Size = UDim2.fromScale(1, 1), TextColor3 = Color3.fromRGB(80, 200, 255), StrokeT = 3, Parent = bb })
			TweenService:Create(bb, TweenInfo.new(0.9), { StudsOffsetWorldSpace = bb.StudsOffsetWorldSpace + Vector3.new(0, 3, 0) }):Play()
			TweenService:Create(l, TweenInfo.new(0.9), { TextTransparency = 1 }):Play()
			task.delay(0.95, function()
				bb:Destroy()
			end)
		end
		local reps = player:GetAttribute("TreadReps") or 0
		repText.Text = (reps % 5) .. "/5"
		levelFill:TweenSize(UDim2.fromScale((reps % 5) / 5, 1), Enum.EasingDirection.Out, Enum.EasingStyle.Quad, 0.25, true)
	end
	levelText.Text = "Level " .. ((player:GetAttribute("TreadLevel") or 0) + 1)
	lastStrength = s
end
player:GetAttributeChangedSignal("Strength"):Connect(refreshStrength)

------------------------------------------------------------- treadmills
local treadFolder = workspace:WaitForChild("KickZooWorld"):WaitForChild("Treadmills")
local treadCooldown = 0
local lastBuyHint = 0

local function refreshTreads()
	-- only your own treadmill shows the Upgrade button
	for _, d in ipairs(treadFolder:GetDescendants()) do
		if d:IsA("ProximityPrompt") then
			local m = d:FindFirstAncestorOfClass("Model")
			d.Enabled = m ~= nil and m:GetAttribute("Base") == myBase
		end
	end
end
treadFolder.DescendantAdded:Connect(function(d)
	if d:IsA("ProximityPrompt") then
		task.defer(refreshTreads)
	end
end)
local function leaveTread(hrp, hum)
	if not onTread then
		return
	end
	local zone = onTread
	onTread = nil
	treadHint.Visible = false
	strGain.Visible = false
	kickBtn.Visible = true
	myBall:show(true)
	AvatarAnim.stop(player.Character)
	treadCooldown = os.clock() + 1
	if hum and hum.Parent then
		hum.AutoRotate = true
		hum.WalkSpeed = Config.walkSpeed(Config.wornPets(pets(), player:GetAttribute("Giant")))
	end
	if hrp and hrp.Parent then
		hrp.CFrame = CFrame.new(zone.Position.X, hrp.Position.Y, zone.Position.Z + 8)
	end
end

local function stepTread()
	local char = player.Character
	local hrp, hum = groundUnder(char)
	if not hrp then
		onTread = nil
		return
	end
	if onTread then
		hrp.CFrame = CFrame.new(onTread.Position.X, hrp.Position.Y, onTread.Position.Z)
		hrp.AssemblyLinearVelocity = Vector3.new(0, math.min(0, hrp.AssemblyLinearVelocity.Y), 0)
		return
	end
	if not ready or os.clock() < treadCooldown then
		return
	end
	for _, m in ipairs(treadFolder:GetChildren()) do
		local zone = m:FindFirstChild("RunZone")
		if zone then
			local lp = zone.CFrame:PointToObjectSpace(hrp.Position)
			if math.abs(lp.X) < 2.3 and math.abs(lp.Z) < 4.8 and math.abs(lp.Y) < 3 then
				if m:GetAttribute("Base") == myBase then
					onTread = zone
					hum.WalkSpeed = 0
					hum.AutoRotate = false
					AvatarAnim.play(char, "Run", { loop = true })
					treadHint.Visible = true
					kickBtn.Visible = false
					myBall:show(false)
					hint.Visible = false
				elseif os.clock() - lastBuyHint > 2 then
					lastBuyHint = os.clock()
					showMessage("This is someone else's treadmill - use the one at your base!")
				end
				return
			end
		end
	end
end

stopBtn.Activated:Connect(function()
	local hrp, hum = groundUnder(player.Character)
	leaveTread(hrp, hum)
end)

LevelUpFx.OnClientEvent:Connect(function(bonus)
	levelUpSub.Text = "Kick Power +" .. Config.format(bonus)
	levelUpLabel.Size = UDim2.fromOffset(260, 40)
	levelUpLabel.Visible = true
	TweenService:Create(levelUpLabel, TweenInfo.new(0.35, Enum.EasingStyle.Back), { Size = UDim2.fromOffset(520, 80) }):Play()
	task.delay(1.6, function()
		levelUpLabel.Visible = false
	end)
end)

AnnounceFx.OnClientEvent:Connect(function(who, animalId, odds, delaySec, giant)
	task.delay(delaySec or 0, function()
		local a = Config.ANIMAL_BY_ID[animalId]
		if not a then
			return
		end
		annWho.Text = string.upper(who) .. " CAUGHT"
		annWhat.Text = (giant and "GIANT " or "") .. string.upper(a.name)
		annOdds.Text = "1 in " .. odds
		announce.Visible = true
		task.delay(4, function()
			announce.Visible = false
		end)
	end)
end)

UserInputService.JumpRequest:Connect(function()
	if onTread then
		local hrp, hum = groundUnder(player.Character)
		leaveTread(hrp, hum)
	end
end)

-- the SHOP stall opens the shop
game:GetService("ProximityPromptService").PromptTriggered:Connect(function(prompt)
	if prompt.Name == "BallPrompt" then
		openBalls()
	elseif prompt.Name == "ShopPrompt" then
		shopOpened = true
		zooPanel.Visible = false
		upPanel.Visible = true
		renderUpgrades()
	end
end)

------------------------------------------------------------------ music
-- soft, relaxed free tracks from the Roblox audio library (APM)
local MUSIC = { 1846889412, 1840993532, 1839639646, 1839893180, 1842310725 }
local MUSIC_VOL = 0.14
local musicGroup = new("SoundGroup", { Name = "KickZooMusicGroup", Volume = 1, Parent = game:GetService("SoundService") })
local music = new("Sound", { Name = "KickZooMusic", Volume = 0, SoundGroup = musicGroup, Parent = game:GetService("SoundService") }, {
	-- take the sharp highs off so it does not get tiring
	new("EqualizerSoundEffect", { HighGain = -9, MidGain = -2, LowGain = 1 }),
})
local musicOn = true
local musicBtn = new("TextButton", { Text = "🔊", Font = FONT, TextScaled = true, Size = UDim2.fromOffset(44, 44), Position = UDim2.fromOffset(16, 6), BackgroundColor3 = Color3.fromRGB(44, 44, 54), Parent = gui }, { corner(14), stroke(3, Color3.new(0, 0, 0)), new("UIPadding", { PaddingTop = UDim.new(0, 8), PaddingBottom = UDim.new(0, 8) }) })
musicBtn.Activated:Connect(function()
	musicOn = not musicOn
	musicBtn.Text = musicOn and "🔊" or "🔇"
	musicGroup.Volume = musicOn and 1 or 0
end)
local function fadeMusic(to, time)
	TweenService:Create(music, TweenInfo.new(time), { Volume = to }):Play()
end
task.spawn(function()
	local order = {}
	for k = 1, #MUSIC do
		order[k] = MUSIC[k]
	end
	local i = #order
	while true do
		i += 1
		if i > #order then -- reshuffle each round so it never feels repetitive
			for k = #order, 2, -1 do
				local j = math.random(k)
				order[k], order[j] = order[j], order[k]
			end
			i = 1
		end
		music.SoundId = "rbxassetid://" .. order[i]
		music.TimePosition = 0
		local t0 = os.clock()
		while not music.IsLoaded and os.clock() - t0 < 10 do
			task.wait(0.2)
		end
		if music.IsLoaded then
			music.Volume = 0
			music:Play()
			fadeMusic(MUSIC_VOL, 4)
			-- play at most ~2.5 minutes, then fade out
			local len = math.min(music.TimeLength, 150)
			while music.IsPlaying do
				if music.TimePosition >= len - 4 then
					break
				end
				task.wait(0.5)
			end
			fadeMusic(0, 4)
			task.wait(4)
			music:Stop()
			-- a quiet break between songs
			task.wait(math.random(25, 45))
		else
			task.wait(2)
		end
	end
end)

refreshMoney()
refreshPen()
refreshCarry()
refreshStrength()
refreshTreads()

------------------------------------------------------- pen animals wander
local function stepPen(dt)
	for _, e in pairs(pen) do
		if e.pos then
			if e.wait > 0 then
				e.wait = e.wait - dt
				e.hop = 0
			else
				if not e.target then
					local m = e.margin or 0
					e.target = Vector3.new(PEN_MIN.X + m + math.random() * (PEN_MAX.X - PEN_MIN.X - 2 * m), 0, PEN_MIN.Z + m + math.random() * (PEN_MAX.Z - PEN_MIN.Z - 2 * m))
				end
				local d = e.target - e.pos
				if d.Magnitude < 0.5 then
					e.target = nil
					e.wait = 1 + math.random() * 3
					if math.random() < 0.4 then
						e.rig:play("Eat", { loop = false })
						task.delay(1.2, function()
							e.rig:play("Idle")
						end)
					end
				else
					local step = math.min(d.Magnitude, (e.giant and 3.5 or 5) * dt)
					e.pos = e.pos + d.Unit * step
					-- animals face -Z, so turn -Z towards where they walk
					e.yaw = math.atan2(-d.X, -d.Z)
					e.hop = (e.hop or 0) + dt * 10
				end
			end
			local y = math.abs(math.sin(e.hop or 0)) * 0.5
			e.rig:setCFrame(CFrame.new(e.pos + Vector3.new(0, y, 0)) * CFrame.Angles(0, e.yaw, 0))
		end
	end
end

----------------------------------------------------------------- tutorial
local GUIDE = {
	kick = Config.PADS[myBase],
	pen = (atBase(Config.BASE_PEN_MIN) + atBase(Config.BASE_PEN_MAX)) / 2,
	tread = atBase(Config.BASE_TREAD),
	shop = Vector3.new(-30, 0, Config.PLAZA_Z + 3),
}
local guideMarker = new("Part", { Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, Transparency = 1, Size = Vector3.new(1, 1, 1), Parent = fx })
local markerGui = new("BillboardGui", { Size = UDim2.fromOffset(70, 70), AlwaysOnTop = true, Adornee = guideMarker, Enabled = false, Parent = gui })
label({ Text = "▼", Font = Enum.Font.LuckiestGuy, Size = UDim2.fromScale(1, 1), TextColor3 = Color3.fromRGB(255, 214, 10), StrokeT = 4, Parent = markerGui })
local chevrons = {}
for i = 1, 24 do
	local m = new("Model", { Name = "GuideArrow", Parent = fx })
	local bars = {}
	for _, s in ipairs({ -1, 1 }) do
		table.insert(bars, { s = s, part = new("Part", { Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, Material = Enum.Material.Neon, Color = Color3.fromRGB(255, 214, 10), Size = Vector3.new(0.7, 0.15, 1.9), Parent = m }) })
	end
	chevrons[i] = bars
end
local guideT = 0

local function totalZoo()
	local n = 0
	for _, c in pairs(zoo()) do
		n = n + c
	end
	return n
end

local function currentStep()
	local n = totalZoo()
	if #pets() > 0 then
		carriedOnce = true
	end
	if n == 0 then
		return "Stand on a KICK PAD and press KICK!", GUIDE.kick
	elseif not carriedOnce then
		return "Pick up your animal in MY ZOO (press R)", GUIDE.pen
	elseif (player:GetAttribute("Strength") or 0) < 10 then
		return "Run on the treadmill to get stronger!", GUIDE.tread
	elseif n < 4 then
		return "Kick again - go farther!", GUIDE.kick
	elseif not shopOpened and (player:GetAttribute("Money") or 0) >= 60 then
		return "Buy upgrades at the UPGRADES stall (press R)", GUIDE.shop
	end
	return nil, nil
end

local function hideChevrons()
	for _, bars in ipairs(chevrons) do
		for _, b in ipairs(bars) do
			b.part.Transparency = 1
		end
	end
end

local function stepGuide(dt)
	guideT = guideT + dt
	local text, target = currentStep()
	local busy = not ready or onTread or camMode ~= "player"
	stepLabel.Text = text or ""
	stepLabel.Visible = text ~= nil and camMode == "player" and not onTread
	local hrp = groundUnder(player.Character)
	if busy or not target or not hrp then
		markerGui.Enabled = false
		hideChevrons()
		return
	end
	guideMarker.CFrame = CFrame.new(target + Vector3.new(0, 7 + math.sin(guideT * 4) * 0.8, 0))
	markerGui.Enabled = true
	local from = Vector3.new(hrp.Position.X, 0, hrp.Position.Z)
	local d = target - from
	local dist = d.Magnitude
	local dir = dist > 0.01 and d.Unit or Vector3.new(0, 0, -1)
	local slide = (guideT * 5) % 3
	for i, bars in ipairs(chevrons) do
		local along = 2 + (i - 1) * 3 + slide
		if along < dist - 2.5 then
			local pos = from + dir * along + Vector3.new(0, 0.15, 0)
			local cf = CFrame.lookAt(pos, pos + dir)
			for _, b in ipairs(bars) do
				b.part.Transparency = 0.1
				b.part.CFrame = cf * CFrame.new(b.s * 0.55, 0, 0) * CFrame.Angles(0, b.s * math.rad(45), 0)
			end
		else
			for _, b in ipairs(bars) do
				b.part.Transparency = 1
			end
		end
	end
end
hint.Visible = false

---------------------------------------------------------------------- loop
RunService.RenderStepped:Connect(function(dt)
	-- power meter: only shows and moves while you stand on a kick pad
	do
		local hrp = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		local onPad = hrp ~= nil and inKickArea(hrp.Position)
		if ready and not onPad then
			meterT, meterVal = 0, 0
		elseif ready then
			meterT = meterT + dt * Config.totalMeterSpeed(level("meter"), Config.wornPets(pets(), player:GetAttribute("Giant")))
			meterVal = 0.5 - 0.5 * math.cos(meterT * math.pi)
		end
		meter.Visible = onPad or not ready
	end
	marker.Position = UDim2.fromScale(0.5, 1 - meterVal)

	-- my ball waits at my feet (it is hidden while you run on a treadmill; walking off shows it again)
	if ready then
		if not onTread and not myBall.shown then
			myBall:show(true)
		end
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
		if f.fire then
			-- the flames calm down as the ball flies
			local calm = 1 - math.min(1, t / 0.7)
			f.fire.part.CFrame = CFrame.new(pos)
			f.fire.fire.Size = 3 + 11 * calm
			f.fire.fire.Heat = 4 + 16 * calm
			f.fire.pe.Rate = 15 + 75 * calm
			f.fire.light.Brightness = 1 + 2 * calm
		end
		if f.mine then
			camTarget = pos
			local d = math.max(0, Config.KICK_LINE_Z - pos.Z)
			distLabel.Text = math.floor(d) .. " m"
			local z = Config.zoneAt(d)
			zoneLabel.Text = z.name
			if f.lastZone ~= z.id then
				f.lastZone = z.id
				zoneBanner.Text = z.name
				zoneBanner.TextColor3 = z.color:Lerp(WHITE, 0.15)
				local zs = zoneBanner:FindFirstChildOfClass("UIStroke")
				if zs then
					zs.Color = z.color:Lerp(Color3.new(0, 0, 0), 0.7)
				end
				zoneBanner.Size = UDim2.fromOffset(300, 40)
				zoneBanner.Visible = true
				TweenService:Create(zoneBanner, TweenInfo.new(0.3, Enum.EasingStyle.Back), { Size = UDim2.fromOffset(500, 70) }):Play()
			end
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
	elseif camMode == "reveal" and revealPos then
		local want = CFrame.lookAt(revealPos + Vector3.new(4, 5, 11), revealPos + Vector3.new(0, 2.5, 0))
		camera.CFrame = camera.CFrame:Lerp(want, 1 - 0.01 ^ dt)
	elseif camMode == "cine" then
		local cf = require(Shared.Cinematic).camera
		if cf then
			camera.CFrame = cf
		end
	elseif camMode == "epic" and revealPos then
		epicSpin = epicSpin + dt * 0.9
		local off = Vector3.new(math.sin(epicSpin) * 14, 6 + math.sin(epicSpin * 0.7) * 2, math.cos(epicSpin) * 14)
		local want = CFrame.lookAt(revealPos + off, revealPos + Vector3.new(0, 2.5, 0))
		camera.CFrame = camera.CFrame:Lerp(want, 1 - 0.02 ^ dt)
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

	if shakeT > 0 then
		shakeT = shakeT - dt
		local m = math.min(shakeT, 0.5) * 1.2
		camera.CFrame = camera.CFrame * CFrame.new((math.random() - 0.5) * m, (math.random() - 0.5) * m, 0)
	end
	stepTread()
	placeCarried()
	stepGuards(dt)
	stepPen(dt)
	stepGuide(dt)
	BlockRig.stepAll(dt)
end)

player.CharacterAdded:Connect(function(char)
	onTread = nil
	treadHint.Visible = false
	local hum = char:WaitForChild("Humanoid", 5)
	if hum then
		hum.WalkSpeed = Config.walkSpeed(Config.wornPets(pets(), player:GetAttribute("Giant")))
	end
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
