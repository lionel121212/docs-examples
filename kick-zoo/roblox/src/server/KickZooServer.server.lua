-- Kick Zoo server: builds the field, owns the economy, rolls animals, saves data.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local MarketplaceService = game:GetService("MarketplaceService")

local Shared = ReplicatedStorage:WaitForChild("KickZoo")
local Config = require(Shared.Config)
local ModelData = require(Shared.ModelData)
require(Shared.EggPets) -- adds the Mystery Egg animals to ModelData
local BlockRig = require(Shared.BlockRig)
local HouseData = require(Shared.HouseData)
local Decor = require(Shared.Decor) -- smooth Blender decorations (trees, rocks, fences...)

-------------------------------------------------------------------- remotes
local remotes = Instance.new("Folder")
remotes.Name = "Remotes"
local KickFn = Instance.new("RemoteFunction")
KickFn.Name = "Kick"
KickFn.Parent = remotes
local BuyFn = Instance.new("RemoteFunction")
BuyFn.Name = "Buy"
BuyFn.Parent = remotes
local KickFx = Instance.new("RemoteEvent")
KickFx.Name = "KickFx"
KickFx.Parent = remotes
local CarryFn = Instance.new("RemoteFunction")
CarryFn.Name = "Carry"
CarryFn.Parent = remotes
local DropFn = Instance.new("RemoteFunction")
DropFn.Name = "Drop"
DropFn.Parent = remotes
local AnnounceFx = Instance.new("RemoteEvent")
AnnounceFx.Name = "Announce"
AnnounceFx.Parent = remotes
local LevelUpFx = Instance.new("RemoteEvent")
LevelUpFx.Name = "TreadLevelUp"
LevelUpFx.Parent = remotes
local BallFn = Instance.new("RemoteFunction")
BallFn.Name = "Ball"
BallFn.Parent = remotes
local AdminFn = Instance.new("RemoteFunction")
AdminFn.Name = "Admin"
AdminFn.Parent = remotes
local GuardFn = Instance.new("RemoteFunction")
GuardFn.Name = "Guard"
GuardFn.Parent = remotes
local StoreFn = Instance.new("RemoteFunction")
StoreFn.Name = "Store"
StoreFn.Parent = remotes
remotes.Parent = Shared

---------------------------------------------------------------------- world
local function block(name, size, cframe, color, parent, material)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cframe
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

local function signText(part, face, text, bg, fg)
	local gui = Instance.new("SurfaceGui")
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	-- text can only grow to 100 px, so big signs get fewer pixels per stud
	local h = (face == Enum.NormalId.Top or face == Enum.NormalId.Bottom) and part.Size.Z or part.Size.Y
	gui.PixelsPerStud = math.clamp(120 / h, 6, 50)
	gui.Parent = part
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	if bg then
		label.BackgroundColor3 = bg
		label.BackgroundTransparency = 0
	else
		label.BackgroundTransparency = 1
	end
	label.TextColor3 = Color3.new(1, 1, 1)
	label.Font = Enum.Font.LuckiestGuy
	label.TextScaled = true
	label.Text = text
	label.ZIndex = 2
	label.Parent = gui
	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0.14, 0)
	pad.PaddingBottom = UDim.new(0.12, 0)
	pad.PaddingLeft = UDim.new(0.06, 0)
	pad.PaddingRight = UDim.new(0.06, 0)
	pad.Parent = label
	-- the letters fade from white at the top to the sign's colour at the bottom
	local grad = Instance.new("UIGradient")
	grad.Rotation = 90
	grad.Color = ColorSequence.new(Color3.new(1, 1, 1), fg:Lerp(Color3.new(1, 1, 1), 0.15))
	grad.Parent = label
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 5
	stroke.Color = Color3.fromRGB(20, 20, 32)
	stroke.LineJoinMode = Enum.LineJoinMode.Round
	stroke.Parent = label
	-- a rounded inner panel with a coloured border behind the text
	local frame = Instance.new("Frame")
	frame.Name = "Panel"
	frame.AnchorPoint = Vector2.new(0.5, 0.5)
	frame.Position = UDim2.fromScale(0.5, 0.5)
	frame.Size = UDim2.new(1, -16, 1, -16)
	frame.BackgroundColor3 = bg or Color3.fromRGB(34, 36, 54)
	frame.BackgroundTransparency = 0
	frame.ZIndex = 1
	frame.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.18, 0)
	corner.Parent = frame
	local border = Instance.new("UIStroke")
	border.Thickness = 6
	border.Color = fg
	border.Parent = frame
	local fgrad = Instance.new("UIGradient")
	fgrad.Rotation = 90
	fgrad.Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromRGB(170, 170, 185))
	fgrad.Parent = frame
	if bg then
		label.BackgroundTransparency = 1
	end
	return label
end

-- a big sign with a title and a smaller line under it
local function signText2(part, face, title, sub, fg, bg)
	local lbl = signText(part, face, title, bg, fg)
	lbl.Size = UDim2.fromScale(1, 0.68)
	local gui = lbl.Parent
	local s2 = Instance.new("TextLabel")
	s2.Name = "Sub"
	s2.BackgroundTransparency = 1
	s2.AnchorPoint = Vector2.new(0.5, 1)
	s2.Position = UDim2.fromScale(0.5, 0.9)
	s2.Size = UDim2.fromScale(0.5, 0.24)
	s2.Font = Enum.Font.FredokaOne
	s2.TextScaled = true
	s2.Text = sub
	s2.TextColor3 = fg:Lerp(Color3.new(1, 1, 1), 0.5)
	s2.ZIndex = 2
	s2.Parent = gui
	local st = Instance.new("UIStroke")
	st.Thickness = 3
	st.Color = Color3.fromRGB(20, 20, 32)
	st.Parent = s2
	return lbl
end

-- treadmills: ONE per base. Its owner upgrades it instead of buying new ones.
local treadmills = {}      -- [base index] = { cf, model, prompt }
local upgradeTreadmill     -- defined with the economy below
local treadFolder
local function buildBaseTreadmill(i, tier)
	local t = Config.TREADMILLS[tier] or Config.TREADMILLS[1]
	local old = treadmills[i]
	if old and old.model then
		old.model:Destroy()
	end
	local cf = CFrame.new(Config.basePos(i, Config.BASE_TREAD))
	local model = BlockRig.buildStatic(ModelData.props.Treadmill, cf, treadFolder, "Treadmill_" .. i, { accent = t.color, collide = true, studs = true })
	model:SetAttribute("Base", i)
	model:SetAttribute("Tier", tier)
	-- invisible box used to find who is running on it
	local zone = block("RunZone", Vector3.new(4.5, 6, 9.5), cf * CFrame.new(0, 3.9, 0.1), Color3.new(1, 1, 1), model)
	zone.Transparency = 1
	zone.CanCollide = false
	zone.CanQuery = false
	zone.CanTouch = false
	local sign = block("Sign", Vector3.new(7, 2.4, 0.4), cf * CFrame.new(0, 7.2, -5.2), Color3.fromRGB(27, 42, 74), model)
	signText(sign, Enum.NormalId.Back, t.name .. "  +" .. Config.format(t.gain) .. "/s", nil, t.color)
	signText(sign, Enum.NormalId.Front, t.name .. "  +" .. Config.format(t.gain) .. "/s", nil, t.color)
	local nextT = Config.TREADMILLS[tier + 1]
	local prompt
	if nextT then
		prompt = Instance.new("ProximityPrompt")
		prompt.Name = "UpgradePrompt"
		prompt.ActionText = "Upgrade $" .. Config.format(nextT.cost)
		prompt.ObjectText = t.name .. " -> " .. nextT.name
		prompt.KeyboardKeyCode = Enum.KeyCode.R
		prompt.HoldDuration = 0
		prompt.MaxActivationDistance = 9
		prompt.RequiresLineOfSight = false
		prompt.Parent = zone
		prompt.Triggered:Connect(function(player)
			upgradeTreadmill(player, i)
		end)
	end
	treadmills[i] = { cf = cf, model = model }
end

-- a cute house on the plaza (made in Blender: blender/house.py)
local function buildHouse(world)
	local cf = CFrame.new(-Config.FIELD_WIDTH / 2 - 26, 0, Config.PLAZA_Z + 4) * CFrame.Angles(0, -math.pi / 2, 0)
	BlockRig.buildStatic(HouseData, cf, world, "House", { collide = true, studs = true })
end

-------------------------------------------------------------- toy-brick look
local LIME = Color3.fromRGB(104, 228, 48)
local LIME2 = Color3.fromRGB(84, 204, 36)
local DIRT = Color3.fromRGB(158, 100, 54)
local DIRT2 = Color3.fromRGB(134, 82, 42)
local WOOD = Color3.fromRGB(212, 156, 84)
local WOOD2 = Color3.fromRGB(170, 116, 58)

local function brick(name, size, cframe, color, parent)
	local p = block(name, size, cframe, color, parent, Enum.Material.Plastic)
	BlockRig.studify(p)
	return p
end

-- a block prop (Tree, Pine, Bush) as its smooth Blender version when it has been uploaded;
-- the factor matches the smooth model's size to the old block prop
local DECOR_FOR = { Tree = { "OakTree", 0.7 }, Pine = { "PineTree", 0.8 }, Bush = { "Bush", 0.75 } }
local function decorProp(name, cf, parent, scale, label)
	local d = DECOR_FOR[name]
	if d and Decor.has(d[1]) then
		return Decor.place(d[1], cf, parent, scale * d[2], function(m)
			BlockRig.buildStatic(ModelData.props[name], cf, m, label or name, { studs = true, scale = scale })
		end)
	end
	return BlockRig.buildStatic(ModelData.props[name], cf, parent, label or name, { studs = true, scale = scale })
end

-- a dirt cliff with a grass top and grass "drips" down its face.
-- side = +1: the cliff is on the +X side of x (its inner face looks at -X); -1 the opposite.
-- axis = "Z" runs along Z, "X" runs along X (then side is +1 for +Z)
local function cliffRow(parent, rng, along0, along1, inner, side, axis, base)
	base = base or 0
	local seg = 16
	local a = along0
	while a < along1 do
		local len = math.min(seg, along1 - a)
		local h = 18 + rng:NextInteger(0, 3) * 5
		local mid = a + len / 2
		local depth = 14
		local function at(off, y)
			if axis == "Z" then
				return CFrame.new(inner + side * off, y, mid)
			end
			return CFrame.new(mid, y, inner + side * off)
		end
		local function sz(d, hh, l)
			if axis == "Z" then
				return Vector3.new(d, hh, l)
			end
			return Vector3.new(l, hh, d)
		end
		brick("Cliff", sz(depth, h - base, len), at(depth / 2, (h + base) / 2 - 1), (rng:NextNumber() < 0.5) and DIRT or DIRT2, parent)
		brick("CliffGrass", sz(depth + 1, 3, len + 0.2), at(depth / 2 - 0.5, h - 1 + 1.5), LIME, parent)
		for _ = 1, rng:NextInteger(1, 3) do
			local dl = rng:NextInteger(2, 4)
			local dh = rng:NextInteger(2, 6)
			local off = rng:NextNumber() * (len - dl) - (len - dl) / 2
			local cf = at(-0.3, h - 1 - dh / 2)
			if axis == "Z" then
				cf = cf * CFrame.new(0, 0, off)
			else
				cf = cf * CFrame.new(off, 0, 0)
			end
			brick("Drip", sz(1.2, dh, dl), cf, LIME, parent)
		end
		a = a + len
	end
end

-- wooden fence from a to b (on the ground)
local FENCE_POST, FENCE_CAP, FENCE_RAIL = Color3.fromRGB(150, 62, 24), Color3.fromRGB(120, 48, 18), Color3.fromRGB(210, 108, 46)
local function fence(parent, a, b, gap)
	gap = gap or 5
	local d = b - a
	local len = d.Magnitude
	local dir = d.Unit
	if Decor.has("Fence") then
		-- smooth wooden segments, 1.6x the Blender size (about 13 studs, 5.4 tall)
		local n = math.max(1, math.floor(len / 12.8 + 0.5))
		local seg = len / n
		for i = 0, n - 1 do
			local mid = a + dir * (seg * (i + 0.5))
			Decor.place("Fence", CFrame.lookAt(mid, mid + dir) * CFrame.Angles(0, math.pi / 2, 0), parent, seg / 8)
		end
		return
	end
	local n = math.max(1, math.floor(len / gap + 0.5))
	for i = 0, n do
		local p = a + dir * (len * i / n)
		-- chunky brick posts with a cap, like toy fences
		brick("FencePost", Vector3.new(1.6, 5, 1.6), CFrame.lookAt(p + Vector3.new(0, 2.5, 0), p + Vector3.new(0, 2.5, 0) + dir), FENCE_POST, parent).CanCollide = true
		brick("FenceCap", Vector3.new(2, 0.6, 2), CFrame.lookAt(p + Vector3.new(0, 5.3, 0), p + Vector3.new(0, 5.3, 0) + dir), FENCE_CAP, parent)
	end
	for _, y in ipairs({ 1.8, 3.7 }) do
		local mid = a + d / 2 + Vector3.new(0, y, 0)
		brick("FenceRail", Vector3.new(0.8, 1, len), CFrame.lookAt(mid, mid + dir), FENCE_RAIL, parent).CanCollide = true
	end
end

-- a shop booth: platform, back wall, counter with things on display, striped
-- awning, a big glowing sign and two lamps. Its front (where you stand) is -Z.
local function stall(parent, cf, colorA, colorB, title, promptName, actionText, kind)
	local m = Instance.new("Model")
	m.Name = title .. "Stall"
	m.Parent = parent
	local dark = colorA:Lerp(Color3.new(0, 0, 0), 0.35)
	brick("Floor", Vector3.new(20, 1, 15), cf * CFrame.new(0, 0.5, 1.5), dark, m)
	brick("BackWall", Vector3.new(18, 11, 1), cf * CFrame.new(0, 6.5, 8), colorA, m)
	for i = -2, 2 do
		brick("WallStripe", Vector3.new(1.4, 11, 1.1), cf * CFrame.new(i * 3.6, 6.5, 8), colorB, m)
	end
	local counter = brick("Counter", Vector3.new(15, 3.4, 3), cf * CFrame.new(0, 2.7, -2), WOOD, m)
	counter.CanCollide = true
	brick("CounterTop", Vector3.new(15.6, 0.6, 3.6), cf * CFrame.new(0, 4.7, -2), WOOD2, m)
	for _, x in ipairs({ -8.6, 8.6 }) do
		brick("Pole", Vector3.new(1, 11, 1), cf * CFrame.new(x, 6.5, -4.5), WOOD2, m)
	end
	for i = 0, 10 do
		local x = -8.8 + i * 1.6
		local c = (i % 2 == 0) and colorA or colorB
		local stripe = brick("Awning", Vector3.new(1.6, 0.5, 14), cf * CFrame.new(x + 0.8, 12.6, 1.2) * CFrame.Angles(math.rad(10), 0, 0), c, m)
		stripe.CanCollide = false
		brick("Valance", Vector3.new(1.6, 1.4, 0.4), cf * CFrame.new(x + 0.8, 11.3, -5.8), c, m)
	end
	-- big glowing sign on top
	local sign = brick("Sign", Vector3.new(15, 4.4, 1), cf * CFrame.new(0, 16.4, -3), Color3.fromRGB(35, 35, 48), m)
	signText(sign, Enum.NormalId.Front, title, colorA:Lerp(Color3.new(0, 0, 0), 0.45), colorB == Color3.new(1, 1, 1) and colorA:Lerp(Color3.new(1, 1, 1), 0.4) or colorB)
	signText(sign, Enum.NormalId.Back, title, colorA:Lerp(Color3.new(0, 0, 0), 0.45), colorB == Color3.new(1, 1, 1) and colorA:Lerp(Color3.new(1, 1, 1), 0.4) or colorB)
	for _, e in ipairs({ { 0, 2.4, 15.6, 0.4 }, { 0, -2.4, 15.6, 0.4 }, { -7.8, 0, 0.4, 5.2 }, { 7.8, 0, 0.4, 5.2 } }) do
		block("SignGlow", Vector3.new(e[3], e[4], 1.2), cf * CFrame.new(e[1], 16.4 + e[2], -3), colorA:Lerp(Color3.new(1, 1, 1), 0.3), m, Enum.Material.Neon)
	end
	-- lamps
	for _, x in ipairs({ -11, 11 }) do
		brick("LampPost", Vector3.new(0.8, 9, 0.8), cf * CFrame.new(x, 4.5, -6), Color3.fromRGB(60, 60, 70), m)
		local bulb = block("Bulb", Vector3.new(1.8, 1.8, 1.8), cf * CFrame.new(x, 9.6, -6), Color3.fromRGB(255, 240, 180), m, Enum.Material.Neon)
		bulb.Shape = Enum.PartType.Ball
		local l = Instance.new("PointLight")
		l.Range = 16
		l.Brightness = 1.5
		l.Color = Color3.fromRGB(255, 230, 170)
		l.Parent = bulb
	end
	-- things on display
	if kind == "balls" then
		local templates = ReplicatedStorage:FindFirstChild("KickZooBalls")
		for i, b in ipairs(Config.BALLS) do
			local at = cf * CFrame.new(-6.4 + (i - 1) * 1.6, 5.65, -2)
			local tpl = templates and templates:FindFirstChild(b.id)
			if tpl then
				local show = tpl:Clone()
				show.Name = "ShowBall"
				show:ScaleTo(0.68)
				show:PivotTo(at * CFrame.Angles(0, i * 0.7, 0.3))
				show.Parent = m
			else
				local ball = block("ShowBall", Vector3.new(1.3, 1.3, 1.3), at, b.color, m, b.neon and Enum.Material.Neon or Enum.Material.SmoothPlastic)
				ball.Shape = Enum.PartType.Ball
			end
		end
	else
		for i, c in ipairs({ Color3.fromRGB(255, 90, 90), Color3.fromRGB(80, 200, 90), Color3.fromRGB(170, 90, 255), Color3.fromRGB(255, 190, 40) }) do
			local cfBox = cf * CFrame.new(-5.4 + (i - 1) * 3.6, 6.1, -2) * CFrame.Angles(0, (i % 2) * 0.4, 0)
			brick("Gift", Vector3.new(2.2, 2.2, 2.2), cfBox, c, m)
			block("Ribbon", Vector3.new(2.3, 2.3, 0.4), cfBox, Color3.new(1, 1, 1), m)
			block("Ribbon", Vector3.new(0.4, 2.3, 2.3), cfBox, Color3.new(1, 1, 1), m)
		end
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = promptName
	prompt.ActionText = actionText
	prompt.ObjectText = title
	prompt.KeyboardKeyCode = Enum.KeyCode.R
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = 14
	prompt.RequiresLineOfSight = false
	prompt.Parent = counter
	return m
end

-- a giant glowing statue of one of our animals, made of bricks
local function giant(parent, id, cf, scale, glow)
	local data = ModelData.animals[id]
	brick("GiantBase", Vector3.new(26, 3, 26), cf * CFrame.new(0, 1.5, 0), Color3.fromRGB(70, 74, 92), parent)
	local model = BlockRig.buildStatic(data, cf * CFrame.new(0, 3, 0), parent, "Giant_" .. id, { scale = scale, collide = true, studs = true })
	local top
	for _, part in ipairs(model:GetChildren()) do
		if part:IsA("BasePart") then
			if not top or part.Position.Y > top.Position.Y then
				top = part
			end
			if part.Material == Enum.Material.Neon or part.Size.Magnitude < 2.5 * scale then
				local light = Instance.new("PointLight")
				light.Color = glow
				light.Brightness = 1.5
				light.Range = 14
				light.Parent = part
			end
		end
	end
	local sparkle = Instance.new("ParticleEmitter")
	sparkle.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	sparkle.Color = ColorSequence.new(glow)
	sparkle.LightEmission = 1
	sparkle.Rate = 12
	sparkle.Lifetime = NumberRange.new(1.5, 2.5)
	sparkle.Speed = NumberRange.new(2, 5)
	sparkle.SpreadAngle = Vector2.new(180, 180)
	sparkle.Size = NumberSequence.new(1.2)
	sparkle.Parent = top
	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.fromOffset(260, 60)
	bb.StudsOffsetWorldSpace = Vector3.new(0, 6, 0)
	bb.MaxDistance = 300
	bb.Adornee = top
	bb.Parent = model
	local lbl = Instance.new("TextLabel")
	lbl.Size = UDim2.fromScale(1, 1)
	lbl.BackgroundTransparency = 1
	lbl.Font = Enum.Font.LuckiestGuy
	lbl.TextScaled = true
	lbl.TextColor3 = glow
	lbl.Text = "GIANT " .. string.upper(Config.ANIMAL_BY_ID[id].name)
	lbl.Parent = bb
	local st = Instance.new("UIStroke")
	st.Thickness = 3
	st.Parent = lbl
	return model
end


------------------------------------------------------------------ biomes
local padParts = {}
local growPad

-- a stepped "brick mountain": each layer smaller than the one below
local function stepped(parent, pos, base, steps, stepH, color, topColor, name)
	local top
	for i = 0, steps - 1 do
		local k = 1 - i / steps
		top = brick(name or "Hill", Vector3.new(base.X * k, stepH, base.Y * k), CFrame.new(pos + Vector3.new(0, stepH * (i + 0.5), 0)), (i == steps - 1 and topColor) or color, parent)
	end
	return top
end

local function glow(part, color, range)
	local l = Instance.new("PointLight")
	l.Color = color
	l.Range = range or 16
	l.Brightness = 2
	l.Parent = part
end

local function fire(part, color)
	local e = Instance.new("ParticleEmitter")
	e.Texture = "rbxasset://textures/particles/fire_main.dds"
	e.Color = ColorSequence.new(color or Color3.fromRGB(255, 140, 40))
	e.LightEmission = 0.8
	e.Rate = 14
	e.Lifetime = NumberRange.new(1, 2)
	e.Speed = NumberRange.new(6, 12)
	e.Size = NumberSequence.new(4, 1)
	e.Parent = part
end

-- every zone gets its own look on both sides of the field
local function buildBiome(parent, rng, z, W, SIDE)
	local FY = Config.FIELD_Y
	local folder = Instance.new("Folder")
	folder.Name = "Biome_" .. z.id
	folder.Parent = parent
	local function spot(s, minOff)
		local x = s * (W / 2 + (minOff or 8) + rng:NextNumber() * (SIDE - 26 - (minOff or 8)))
		local d = z.from + 8 + rng:NextNumber() * (z.to - z.from - 16)
		return Vector3.new(x, FY, -d)
	end
	local function prop(name, pos, scale)
		decorProp(name, CFrame.new(pos) * CFrame.Angles(0, rng:NextNumber() * math.pi * 2, 0), folder, scale)
	end
	-- lots of the zone's own props (trees, cacti, pines, rocks, crystals), big and small
	local count = math.floor((z.to - z.from) / (z.from >= 800 and 13 or 7))
	for _ = 1, count do
		for _, s in ipairs({ -1, 1 }) do
			prop(z.props[rng:NextInteger(1, #z.props)], spot(s, 6), 1 + rng:NextNumber() * 1.8)
		end
	end
	local big = math.max(2, math.floor((z.to - z.from) / 60))
	for i = 1, big do
		for _, s in ipairs({ -1, 1 }) do
			local pos = spot(s, 40)
			if z.id == "meadow" then
				prop("Tree", pos, 3 + rng:NextNumber())
				local pond = block("Pond", Vector3.new(22, 0.4, 14), CFrame.new(pos + Vector3.new(-s * 18, 0.1, 6)), Color3.fromRGB(70, 170, 255), folder, Enum.Material.Glass)
				pond.Transparency = 0.15
				for _ = 1, 6 do
					local fp = pos + Vector3.new(rng:NextNumber(-14, 14), 0.5, rng:NextNumber(-14, 14))
					if Decor.has("Flowers") then
						Decor.place("Flowers", CFrame.new(fp - Vector3.new(0, 0.5, 0)) * CFrame.Angles(0, rng:NextNumber() * 6.28, 0), folder, 1.2 + rng:NextNumber() * 0.6)
						continue
					end
					brick("Flower", Vector3.new(1, 1, 1), CFrame.new(fp), ({ Color3.fromRGB(255, 90, 140), Color3.fromRGB(255, 230, 60), Color3.fromRGB(255, 255, 255), Color3.fromRGB(160, 110, 255) })[rng:NextInteger(1, 4)], folder)
				end
			elseif z.id == "desert" then
				stepped(folder, pos, Vector2.new(34, 34), 7, 4, Color3.fromRGB(226, 184, 100), Color3.fromRGB(255, 215, 90), "Pyramid")
				brick("Dune", Vector3.new(30, 3, 16), CFrame.new(pos + Vector3.new(-s * 6, 1.5, 30)), Color3.fromRGB(240, 205, 125), folder)
			elseif z.id == "snow" then
				stepped(folder, pos, Vector2.new(40, 36), 9, 5, Color3.fromRGB(236, 244, 255), Color3.fromRGB(180, 235, 255), "Mountain")
				for _ = 1, 3 do
					local ice = block("IceSpike", Vector3.new(2, 10 + rng:NextNumber() * 10, 2), CFrame.new(pos + Vector3.new(rng:NextNumber(-24, 24), 5, rng:NextNumber(24, 34))) * CFrame.Angles(rng:NextNumber(-0.3, 0.3), 0, rng:NextNumber(-0.3, 0.3)), Color3.fromRGB(150, 230, 255), folder, Enum.Material.Neon)
					ice.Transparency = 0.2
				end
			elseif z.id == "lava" then
				local top = stepped(folder, pos, Vector2.new(40, 40), 8, 5, Color3.fromRGB(70, 40, 36), Color3.fromRGB(50, 30, 28), "Volcano")
				local crater = block("Crater", Vector3.new(6, 0.6, 6), top.CFrame * CFrame.new(0, 2.6, 0), Color3.fromRGB(255, 110, 20), folder, Enum.Material.Neon)
				glow(crater, Color3.fromRGB(255, 120, 40), 30)
				fire(crater)
				local pool = block("LavaPool", Vector3.new(24, 0.4, 14), CFrame.new(pos + Vector3.new(-s * 10, 0.1, 32)), Color3.fromRGB(255, 90, 20), folder, Enum.Material.Neon)
				glow(pool, Color3.fromRGB(255, 100, 30), 20)
			elseif z.id == "crystal" then
				-- giant crystal clusters and a glowing cave arch
				for k = 1, 5 do
					local h = 10 + rng:NextNumber() * 22
					local c = block("BigCrystal", Vector3.new(4 + rng:NextNumber() * 3, h, 4 + rng:NextNumber() * 3), CFrame.new(pos + Vector3.new(rng:NextNumber(-12, 12), h / 2 - 1, rng:NextNumber(-12, 12))) * CFrame.Angles(rng:NextNumber(-0.35, 0.35), rng:NextNumber() * 3, rng:NextNumber(-0.35, 0.35)), ({ Color3.fromRGB(80, 240, 230), Color3.fromRGB(120, 160, 255), Color3.fromRGB(230, 120, 255) })[rng:NextInteger(1, 3)], folder, Enum.Material.Neon)
					c.Transparency = 0.15
					if k == 1 then glow(c, c.Color, 28) end
				end
				local rock = Color3.fromRGB(60, 70, 90)
				brick("CaveArch", Vector3.new(6, 26, 8), CFrame.new(pos + Vector3.new(-14, 13, 34)), rock, folder)
				brick("CaveArch", Vector3.new(6, 26, 8), CFrame.new(pos + Vector3.new(14, 13, 34)), rock, folder)
				brick("CaveArch", Vector3.new(34, 6, 8), CFrame.new(pos + Vector3.new(0, 28, 34)), rock, folder)
			elseif z.id == "thunder" then
				local top = stepped(folder, pos, Vector2.new(44, 40), 11, 6, Color3.fromRGB(80, 86, 110), Color3.fromRGB(230, 240, 255), "Peak")
				local cloud = brick("StormCloud", Vector3.new(40, 8, 26), CFrame.new(top.Position + Vector3.new(0, 26, 0)), Color3.fromRGB(70, 74, 96), folder)
				cloud.CanCollide = false
				-- a zig-zag lightning bolt from the cloud to the peak
				local y = cloud.Position.Y - 4
				for k = 1, 4 do
					local bolt = block("Lightning", Vector3.new(1.2, 6, 1.2), CFrame.new(top.Position + Vector3.new((k % 2 == 0) and 2 or -2, y - top.Position.Y - 3, 0)) * CFrame.Angles(0, 0, (k % 2 == 0) and 0.5 or -0.5), Color3.fromRGB(255, 250, 120), folder, Enum.Material.Neon)
					bolt.CanCollide = false
					if k == 2 then glow(bolt, Color3.fromRGB(255, 250, 150), 40) end
					y = y - 5.5
				end
			elseif z.id == "ocean" then
				local sea = block("Sea", Vector3.new(60, 0.6, 56), CFrame.new(pos + Vector3.new(0, 0.2, 0)), Color3.fromRGB(40, 150, 255), folder, Enum.Material.Glass)
				sea.Transparency = 0.2
				for _ = 1, 8 do
					local h = 3 + rng:NextNumber() * 7
					brick("Coral", Vector3.new(2, h, 2), CFrame.new(pos + Vector3.new(rng:NextNumber(-24, 24), h / 2, rng:NextNumber(-22, 22))), ({ Color3.fromRGB(255, 90, 120), Color3.fromRGB(255, 160, 60), Color3.fromRGB(180, 90, 255), Color3.fromRGB(255, 230, 80) })[rng:NextInteger(1, 4)], folder)
				end
				-- a little sunken ship
				local wood = Color3.fromRGB(130, 82, 40)
				local hull = brick("Ship", Vector3.new(10, 5, 24), CFrame.new(pos + Vector3.new(-s * 14, 2, 10)) * CFrame.Angles(0, 0.4, 0.25), wood, folder)
				brick("Mast", Vector3.new(1.2, 20, 1.2), hull.CFrame * CFrame.new(0, 12, 0), wood, folder)
				brick("Sail", Vector3.new(9, 9, 0.4), hull.CFrame * CFrame.new(0, 14, -0.8), Color3.fromRGB(245, 240, 225), folder)
			elseif z.id == "sun" then
				local top = stepped(folder, pos, Vector2.new(42, 42), 8, 4, Color3.fromRGB(230, 175, 70), Color3.fromRGB(255, 220, 90), "Temple")
				local sun = block("SunOrb", Vector3.new(8, 8, 8), top.CFrame * CFrame.new(0, 8, 0), Color3.fromRGB(255, 200, 40), folder, Enum.Material.Neon)
				sun.Shape = Enum.PartType.Ball
				glow(sun, Color3.fromRGB(255, 190, 60), 50)
				fire(sun, Color3.fromRGB(255, 200, 60))
				for _, ox in ipairs({ -18, 18 }) do
					brick("Pillar", Vector3.new(3, 16, 3), CFrame.new(pos + Vector3.new(ox, 8, 30)), Color3.fromRGB(250, 235, 200), folder)
					brick("PillarTop", Vector3.new(5, 1.5, 5), CFrame.new(pos + Vector3.new(ox, 16.7, 30)), Color3.fromRGB(255, 200, 60), folder)
				end
			elseif z.id == "void" then
				for k = 1, 4 do
					local h = 16 + rng:NextNumber() * 26
					local col = ({ Color3.fromRGB(170, 70, 255), Color3.fromRGB(0, 230, 255), Color3.fromRGB(255, 60, 200) })[rng:NextInteger(1, 3)]
					brick("VoidPillar", Vector3.new(5, h, 5), CFrame.new(pos + Vector3.new(rng:NextNumber(-18, 18), h / 2, rng:NextNumber(-18, 18))), Color3.fromRGB(25, 18, 40), folder)
					local cube = block("FloatCube", Vector3.new(5, 5, 5), CFrame.new(pos + Vector3.new(rng:NextNumber(-20, 20), 30 + rng:NextNumber() * 30, rng:NextNumber(-20, 20))) * CFrame.Angles(rng:NextNumber() * 3, rng:NextNumber() * 3, 0), col, folder, Enum.Material.Neon)
					cube.CanCollide = false
					if k == 1 then glow(cube, col, 40) end
				end
				local portal = block("Portal", Vector3.new(1, 22, 22), CFrame.new(pos + Vector3.new(0, 13, 32)) * CFrame.Angles(0, math.pi / 2, 0), Color3.fromRGB(150, 60, 255), folder, Enum.Material.Neon)
				portal.Shape = Enum.PartType.Cylinder
				portal.CFrame = CFrame.new(pos + Vector3.new(0, 13, 32)) * CFrame.Angles(0, math.pi / 2, 0)
				portal.Transparency = 0.25
				glow(portal, Color3.fromRGB(170, 80, 255), 50)
			else
				local island = brick("Island", Vector3.new(20, 4, 20), CFrame.new(pos + Vector3.new(0, 24 + rng:NextNumber() * 14, 0)), Color3.fromRGB(120, 80, 220), folder)
				local c = block("Crystal", Vector3.new(3, 10, 3), island.CFrame * CFrame.new(0, 7, 0) * CFrame.Angles(0, 0.6, 0.2), Color3.fromRGB(255, 120, 230), folder, Enum.Material.Neon)
				glow(c, Color3.fromRGB(255, 120, 230), 24)
				local planet = block("Planet", Vector3.new(16, 16, 16), CFrame.new(pos + Vector3.new(0, 70 + rng:NextNumber() * 30, -20)), ({ Color3.fromRGB(255, 150, 60), Color3.fromRGB(90, 200, 255), Color3.fromRGB(255, 110, 200) })[rng:NextInteger(1, 3)], folder, Enum.Material.Neon)
				planet.Shape = Enum.PartType.Ball
				planet.CanCollide = false
			end
		end
	end
end

local function buildWorld()
	local world = Instance.new("Folder")
	world.Name = "KickZooWorld"
	world.Parent = workspace
	local W = Config.FIELD_WIDTH
	local rng = Random.new(7)
	local TILE = 10
	local FY = Config.FIELD_Y
	local SIDE = 100

	-- start area: lime checkerboard of studded bricks (bases in front, plaza behind).
	-- It reaches all the way to the side cliffs and the back cliff, so there is no gap anywhere.
	local DEPTH = Config.PLAZA_Z + 30
	local SW = W + 2 * SIDE
	for ix = 0, SW / TILE - 1 do
		for iz = 0, (DEPTH + 10) / TILE do
			local c = ((ix + iz) % 2 == 0) and LIME or LIME2
			brick("StartArea", Vector3.new(TILE, 1, TILE), CFrame.new(-SW / 2 + TILE / 2 + ix * TILE, -0.5, TILE / 2 + iz * TILE), c, world)
		end
	end
	block("KickLine", Vector3.new(W, 0.05, 1), CFrame.new(0, 0.03, 0), Color3.new(1, 1, 1), world, Enum.Material.Neon)
	local spawn = Instance.new("SpawnLocation")
	spawn.Anchored = true
	spawn.Size = Vector3.new(12, 1, 12)
	spawn.CFrame = CFrame.new(0, 0.01, Config.PLAZA_Z)
	spawn.Color = Color3.fromRGB(255, 107, 26)
	spawn.Material = Enum.Material.Plastic
	spawn.TopSurface = Enum.SurfaceType.Studs
	spawn.Duration = 0
	spawn.Neutral = true
	spawn.Parent = world

	-- zones: checkerboards in each zone's colours
	for zi, z in ipairs(Config.ZONES) do
		local c1 = z.color
		local c2 = z.color:Lerp(Color3.new(0, 0, 0), 0.12)
		local len = z.to - z.from
		local row = 0
		local FT = z.from >= 900 and 40 or 20
		-- a river with two bridges between this world and the one before it
		local prev = Config.ZONES[zi - 1]
		if prev then
			local g0, g1 = prev.to, z.from
			local gl = g1 - g0
			local full = W + 2 * SIDE
			brick("RiverBed", Vector3.new(full, 1, gl), CFrame.new(0, FY - 4.5, -(g0 + gl / 2)), Color3.fromRGB(120, 96, 70), world)
			local water = block("River", Vector3.new(full, 3, gl - 2), CFrame.new(0, FY - 2.6, -(g0 + gl / 2)), Color3.fromRGB(30, 110, 210), world, Enum.Material.Glass)
			water.Transparency = 0.12
			water.CanCollide = false
			for _, zz in ipairs({ g0 + 1, g1 - 1 }) do
				brick("RiverBank", Vector3.new(full, 5, 2), CFrame.new(0, FY - 2.5, -zz), Color3.fromRGB(150, 150, 160), world)
			end
			for _, bx in ipairs({ -W / 4, W / 4 }) do
				if Decor.has("Bridge") then
					-- smooth arched bridge along Z; its deck ends (0.62 studs up at scale 1) meet the banks
					local bs = (gl + 2) / 16
					Decor.place("Bridge", CFrame.new(bx, FY - 0.62 * bs, -(g0 + gl / 2)) * CFrame.Angles(0, math.pi / 2, 0), world, bs)
					continue
				end
				for k = 0, math.floor(gl / 2) - 1 do
					brick("Bridge", Vector3.new(12, 0.8, 1.8), CFrame.new(bx, FY - 0.2 + math.sin(k / (gl / 2) * math.pi) * 2.5, -(g0 + 1 + k * 2)), (k % 2 == 0) and WOOD or WOOD2, world)
				end
				for _, side in ipairs({ -6, 6 }) do
					brick("BridgeRail", Vector3.new(0.6, 1, gl), CFrame.new(bx + side, FY + 2.6, -(g0 + gl / 2)), WOOD2, world)
				end
			end
		end
		for d = z.from, z.to - 1, FT do
			local l = math.min(FT, z.to - d)
			for ix = 0, W / FT - 1 do
				brick("Ground", Vector3.new(FT, 1, l), CFrame.new(-W / 2 + FT / 2 + ix * FT, FY - 0.5, -(d + l / 2)), ((ix + row) % 2 == 0) and c1 or c2, world)
			end
			row = row + 1
		end
		for _, s in ipairs({ -1, 1 }) do
			brick("Side", Vector3.new(SIDE, 1, len), CFrame.new(s * (W / 2 + SIDE / 2), FY - 0.6, -(z.from + len / 2)), c2:Lerp(Color3.new(0, 0, 0), 0.08), world)
		end
		if z.from > 0 then
			-- a big gate: two striped towers and a framed sign with the world's name
			local accent = z.color:Lerp(Color3.new(1, 1, 1), 0.35)
			local deep = z.color:Lerp(Color3.new(0, 0, 0), 0.4)
			for _, s in ipairs({ -1, 1 }) do
				for k = 0, 6 do
					brick("GateTower", Vector3.new(6, 4, 6), CFrame.new(s * 44, FY + 2 + k * 4, -z.from - 3), (k % 2 == 0) and deep or accent, world)
				end
				brick("GateCap", Vector3.new(8, 2, 8), CFrame.new(s * 44, FY + 30, -z.from - 3), Color3.new(1, 1, 1), world)
				local orb = block("GateOrb", Vector3.new(4, 4, 4), CFrame.new(s * 44, FY + 33, -z.from - 3), accent, world, Enum.Material.Neon)
				orb.Shape = Enum.PartType.Ball
			end
		end
		-- wooden fences along the field
		for _, s in ipairs({ -1, 1 }) do
			fence(world, Vector3.new(s * (W / 2 + 1), FY, -z.from), Vector3.new(s * (W / 2 + 1), FY, -z.to), 8)
		end
	end

	-- dirt-and-grass cliffs all around
	local cliffs = Instance.new("Folder")
	cliffs.Name = "Cliffs"
	cliffs.Parent = world
	local EDGE = W / 2 + SIDE
	cliffRow(cliffs, rng, -Config.MAX_DISTANCE - 20, 0, EDGE, 1, "Z", FY)
	cliffRow(cliffs, rng, -Config.MAX_DISTANCE - 20, 0, -EDGE, -1, "Z", FY)
	cliffRow(cliffs, rng, 0, DEPTH + 10, EDGE, 1, "Z")
	cliffRow(cliffs, rng, 0, DEPTH + 10, -EDGE, -1, "Z")
	cliffRow(cliffs, rng, -EDGE - 14, EDGE + 14, DEPTH + 10, 1, "X")
	cliffRow(cliffs, rng, -EDGE - 14, EDGE + 14, -Config.MAX_DISTANCE - 20, -1, "X", FY)

	-- the kick platform ends in a dirt cliff: the field lies far below
	brick("PlatformCliff", Vector3.new(2 * EDGE, -FY, 4), CFrame.new(0, FY / 2 - 0.5, -2), DIRT, world)
	for i = 0, 2 * EDGE / 8 - 1 do
		local x = -EDGE + 4 + i * 8
		local dh = 2 + (i * 7 % 5)
		brick("Drip", Vector3.new(8, dh, 1.2), CFrame.new(x, -1 - dh / 2, -4.3), LIME, world)
	end
	local wall = block("PlatformWall", Vector3.new(2 * EDGE, 60, 1), CFrame.new(0, 29, -0.6), Color3.new(1, 1, 1), world)
	wall.Transparency = 1
	wall.CanQuery = false

	-- the bases: every player gets one with a kick pad, a treadmill and a zoo pen
	local pads = Instance.new("Folder")
	pads.Name = "KickPads"
	pads.Parent = world
	treadFolder = Instance.new("Folder")
	treadFolder.Name = "Treadmills"
	treadFolder.Parent = world
	local basesFolder = Instance.new("Folder")
	basesFolder.Name = "Bases"
	basesFolder.Parent = world
	for i, b in ipairs(Config.BASES) do
		local o = Config.basePos(i)
		local hw = Config.BASE_WIDTH / 2
		-- coloured border so you can see where each base is
		local BD = Config.BASE_DEPTH
		for _, x in ipairs({ -hw + 0.75, hw - 0.75 }) do
			brick("BaseEdge", Vector3.new(1.5, 0.4, BD), CFrame.new(o + Vector3.new(x, 0.2, BD / 2)), b.color, basesFolder)
		end
		for _, z in ipairs({ 0.75, BD }) do
			brick("BaseEdge", Vector3.new(Config.BASE_WIDTH, 0.4, 1.5), CFrame.new(o + Vector3.new(0, 0.2, z)), b.color, basesFolder)
		end
		-- the owner's name on a sign at the back
		local deep = b.color:Lerp(Color3.new(0, 0, 0), 0.55)
		for _, post in ipairs({ -11, 11 }) do
			for k = 0, 3 do
				brick("BasePost", Vector3.new(2, 3, 2), CFrame.new(o + Vector3.new(post, 1.5 + k * 3, BD + 1)), (k % 2 == 0) and b.color or Color3.new(1, 1, 1), basesFolder)
			end
			local orb = block("BaseOrb", Vector3.new(2.4, 2.4, 2.4), CFrame.new(o + Vector3.new(post, 13.4, BD + 1)), b.color, basesFolder, Enum.Material.Neon)
			orb.Shape = Enum.PartType.Ball
		end
		brick("BaseSignFrame", Vector3.new(21, 6.4, 0.8), CFrame.new(o + Vector3.new(0, 9, BD + 0.3)), Color3.new(1, 1, 1), basesFolder)
		local sign = brick("BaseSign", Vector3.new(20, 5.6, 1), CFrame.new(o + Vector3.new(0, 9, BD + 1)), deep, basesFolder)
		sign.Name = "BaseSign" .. i
		signText(sign, Enum.NormalId.Back, "FREE BASE", deep, b.color:Lerp(Color3.new(1, 1, 1), 0.2)).Name = "Owner"
		signText(sign, Enum.NormalId.Front, "FREE BASE", deep, b.color:Lerp(Color3.new(1, 1, 1), 0.2)).Name = "Owner"
		-- a garden path with flowers and bushes between this base and the next one
		if i < #Config.BASES then
			local gx = (b.x + Config.BASES[i + 1].x) / 2
			for k = 0, math.floor(BD / 5.6) - 1 do
				brick("Path", Vector3.new(6, 0.3, 5.4), CFrame.new(gx, 0.15, Config.BASE_Z + 3 + k * 5.6), k % 2 == 0 and Color3.fromRGB(255, 160, 135) or Color3.fromRGB(255, 205, 185), basesFolder)
			end
			for k = 0, math.floor(BD / 9) - 1 do
				local fz = Config.BASE_Z + 6 + k * 9
				if Decor.has("Flowers") then
					for _, sx in ipairs({ -6.5, 6.5 }) do
						Decor.place(k % 3 == 1 and "Bush" or "Flowers", CFrame.new(gx + sx, 0, fz) * CFrame.Angles(0, (k + i) * 1.7, 0), basesFolder, k % 3 == 1 and 0.55 or 1.7)
					end
					continue
				end
				for _, sx in ipairs({ -4.5, 4.5, -9, 9 }) do
					brick("Flower", Vector3.new(1.2, 1.2, 1.2), CFrame.new(gx + sx, 0.6, fz), ({ Color3.fromRGB(255, 90, 140), Color3.fromRGB(255, 230, 60), Color3.new(1, 1, 1), Color3.fromRGB(160, 110, 255) })[(k + i) % 4 + 1], basesFolder)
				end
			end
			decorProp("Tree", CFrame.new(gx, 0, Config.BASE_Z + BD - 6), basesFolder, 1.4)
			decorProp("Tree", CFrame.new(gx, 0, Config.BASE_Z + 8) * CFrame.Angles(0, 2, 0), basesFolder, 1.2)
		end
		buildBaseTreadmill(i, 1)
	end
	for i, pos in ipairs(Config.PADS) do
		local ring = block("PadRing", Vector3.new(0.4, 8.4, 8.4), CFrame.new(pos + Vector3.new(0, 0.2, 0)) * CFrame.Angles(0, 0, math.pi / 2), Color3.new(1, 1, 1), pads, Enum.Material.Neon)
		ring.Shape = Enum.PartType.Cylinder
		local pad = block("KickPad" .. i, Vector3.new(0.6, 7, 7), CFrame.new(pos + Vector3.new(0, 0.3, 0)) * CFrame.Angles(0, 0, math.pi / 2), Config.BASES[i].color, pads, Enum.Material.Plastic)
		pad.Shape = Enum.PartType.Cylinder
		pad:SetAttribute("Index", i)
		padParts[i] = { pad = pad, ring = ring }
	end

	-- distance markers every 50 m
	local d = 50
	while d < Config.MAX_DISTANCE - 20 do
		local z = Config.zoneAt(d)
		if d >= z.from + 5 and d <= z.to - 5 then
			block("Line", Vector3.new(W, 0.05, 0.5), CFrame.new(0, FY + 0.03, -d), Color3.new(1, 1, 1), world).Transparency = 0.5
			for _, sx in ipairs({ -1, 1 }) do
				if Decor.has("Sign") then
					-- a wooden sign facing the kicker (+Z), the distance on an invisible plate over the board
					local S = 2.2
					local cf = CFrame.new(sx * (W / 2 + 6), FY, -d) * CFrame.Angles(0, math.pi, 0)
					Decor.place("Sign", cf, world, S)
					local bd = Decor.part("Sign", "Board")
					local plate = block("MarkerText", Vector3.new(bd.s[1] * 0.9 * S, bd.s[2] * 0.8 * S, 0.1), cf * CFrame.new(bd.c[1] * S, bd.c[2] * S, (bd.c[3] - bd.s[3] / 2) * S - 0.12), Color3.new(1, 1, 1), world)
					plate.Transparency = 1
					plate.CanCollide = false
					plate.CanQuery = false
					local lbl = signText(plate, Enum.NormalId.Front, d .. " m", nil, Color3.fromRGB(255, 214, 140))
					lbl.Parent.Panel:Destroy() -- the wooden board is the panel
					continue
				end
				brick("MarkerPost", Vector3.new(1, 5, 1), CFrame.new(sx * (W / 2 + 5), FY + 2.5, -d), Color3.new(1, 1, 1), world)
				local sign = brick("Marker", Vector3.new(8, 4, 0.8), CFrame.new(sx * (W / 2 + 5), FY + 6.5, -d), z.color:Lerp(Color3.new(0, 0, 0), 0.5), world)
				signText(sign, Enum.NormalId.Back, d .. " m", z.color:Lerp(Color3.new(0, 0, 0), 0.5), z.color:Lerp(Color3.new(1, 1, 1), 0.3))
			end
		end
		d = d + (d < 1000 and 50 or 100)
	end

	-- Blender props along the sides
	local props = Instance.new("Folder")
	props.Name = "Props"
	props.Parent = world
	for _, z in ipairs(Config.ZONES) do
		buildBiome(props, rng, z, W, SIDE)
	end

	-- the plaza behind the bases: shops, the house and the giant statues
	buildHouse(world)
	local PZ = Config.PLAZA_Z
	stall(world, CFrame.new(-30, 0, PZ + 10), Color3.fromRGB(47, 140, 255), Color3.new(1, 1, 1), "UPGRADES", "ShopPrompt", "Upgrades", "shop")
	stall(world, CFrame.new(30, 0, PZ + 10), Color3.fromRGB(255, 200, 40), Color3.fromRGB(232, 51, 59), "BALLS", "BallPrompt", "Buy balls", "balls")
	-- animals face -Z; turn them to look at the plaza
	giant(world, "dragon", CFrame.new(-120, 0, PZ + 14) * CFrame.Angles(0, math.rad(-40), 0), 9, Color3.fromRGB(255, 120, 40))
	giant(world, "unicorn", CFrame.new(120, 0, PZ + 14) * CFrame.Angles(0, math.rad(40), 0), 9, Color3.fromRGB(190, 120, 255))

	-- a warm sunset: red, orange and purple sky with the first stars, but the ground stays bright
	Lighting.ClockTime = 18.05
	Lighting.GeographicLatitude = 20
	Lighting.Brightness = 3
	Lighting.Ambient = Color3.fromRGB(120, 100, 120)
	Lighting.OutdoorAmbient = Color3.fromRGB(235, 200, 205)
	Lighting.EnvironmentDiffuseScale = 0.5
	Lighting.EnvironmentSpecularScale = 0.4
	Lighting.FogStart = 250
	Lighting.FogEnd = 1600
	Lighting.FogColor = Color3.fromRGB(245, 165, 150)
	local sky = Lighting:FindFirstChildOfClass("Sky") or Instance.new("Sky")
	sky.StarCount = 3000
	sky.CelestialBodiesShown = true
	sky.Parent = Lighting
	local atmo = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
	atmo.Density = 0.38
	atmo.Offset = 0.25
	atmo.Color = Color3.fromRGB(255, 125, 90)
	atmo.Decay = Color3.fromRGB(165, 65, 150)
	atmo.Glare = 1
	atmo.Haze = 2.2
	atmo.Parent = Lighting
	local cc = Instance.new("ColorCorrectionEffect")
	cc.Saturation = 0.28
	cc.Contrast = 0.06
	cc.TintColor = Color3.fromRGB(255, 245, 240)
	cc.Parent = Lighting
	local bloom = Instance.new("BloomEffect")
	bloom.Intensity = 0.6
	bloom.Size = 26
	bloom.Threshold = 1.15
	bloom.Parent = Lighting
	local rays = Instance.new("SunRaysEffect")
	rays.Intensity = 0.06
	rays.Spread = 0.6
	rays.Parent = Lighting
	local clouds = Instance.new("Clouds")
	clouds.Cover = 0.5
	clouds.Density = 0.55
	clouds.Parent = workspace.Terrain
end
buildWorld()

------------------------------------------------------------------ map polish
-- paths, flowers, rocks, a big kick gate, lit lanes, waterfalls and a look for every world
do
	local world = workspace:FindFirstChild("KickZooWorld")
	local deco = Instance.new("Folder")
	deco.Name = "MapPolish"
	local W, FY, PZ = Config.FIELD_WIDTH, Config.FIELD_Y, Config.PLAZA_Z
	local rng = Random.new(42)
	local STONES = { Color3.fromRGB(255, 196, 150), Color3.fromRGB(235, 225, 210), Color3.fromRGB(255, 225, 140), Color3.fromRGB(200, 215, 235) }

	-- stepping-stone path from a to b (on the start platform)
	local function path(a, b, wide)
		local d = (b - a)
		local len = d.Magnitude
		local dir = d.Unit
		local side = Vector3.new(-dir.Z, 0, dir.X)
		local n = math.floor(len / 4.4)
		for k = 0, n do
			local p = a + dir * (k * len / math.max(n, 1))
			for w = 1, wide or 1 do
				local off = (w - (wide + 1) / 2) * 4.2
				local j = Vector3.new(rng:NextNumber() - 0.5, 0, rng:NextNumber() - 0.5) * 0.5
				local st = brick("PathStone", Vector3.new(3.8, 0.3, 3.8), CFrame.new(p + side * off + j + Vector3.new(0, 0.15, 0)) * CFrame.Angles(0, rng:NextNumber() * 0.3 - 0.15, 0), STONES[(k + w) % #STONES + 1], deco)
				st.CanQuery = false
			end
		end
	end
	local ROAD_Z = Config.ROAD_Z
	local BACK = Config.BASE_Z + Config.BASE_DEPTH
	path(Vector3.new(-290, 0, ROAD_Z), Vector3.new(290, 0, ROAD_Z), 2)            -- main road behind the bases
	path(Vector3.new(0, 0, ROAD_Z + 4), Vector3.new(0, 0, PZ - 7), 2)              -- spawn -> road
	for _, x in ipairs({ -30, 30 }) do
		path(Vector3.new(x * 0.25, 0, PZ + 2), Vector3.new(x, 0, PZ + 4), 1)      -- spawn -> shops
	end
	path(Vector3.new(0, 0, PZ + 7), Vector3.new(0, 0, PZ + 22), 1)                  -- spawn -> leaderboard
	for i = 1, #Config.BASES do
		local o = Config.basePos(i)
		path(Vector3.new(o.X, 0, BACK + 4), Vector3.new(o.X, 0, ROAD_Z - 3), 1)           -- road -> each base
	end
	for _, x in ipairs({ -120, 120 }) do
		path(Vector3.new(x * 0.6, 0, ROAD_Z + 3), Vector3.new(x, 0, PZ + 4), 1)     -- road -> giant statues
	end

	-- little decorations: flowers, rocks, bushes, mushrooms
	local FLOWERS = { Color3.fromRGB(255, 90, 140), Color3.fromRGB(255, 230, 60), Color3.new(1, 1, 1), Color3.fromRGB(160, 110, 255), Color3.fromRGB(255, 140, 40), Color3.fromRGB(90, 190, 255) }
	local function flower(pos)
		if Decor.has("Flowers") then
			Decor.place("Flowers", CFrame.new(pos) * CFrame.Angles(0, rng:NextNumber() * 6.28, 0), deco, 1.1 + rng:NextNumber() * 0.7)
			return
		end
		local c = FLOWERS[rng:NextInteger(1, #FLOWERS)]
		local h = 1 + rng:NextNumber() * 1.2
		block("Stem", Vector3.new(0.3, h, 0.3), CFrame.new(pos + Vector3.new(0, h / 2, 0)), Color3.fromRGB(60, 170, 50), deco).CanCollide = false
		local head = brick("Bloom", Vector3.new(1.1, 0.6, 1.1), CFrame.new(pos + Vector3.new(0, h + 0.2, 0)) * CFrame.Angles(0, rng:NextNumber(), 0), c, deco)
		head.CanCollide = false
		block("BloomMid", Vector3.new(0.5, 0.2, 0.5), CFrame.new(pos + Vector3.new(0, h + 0.55, 0)), Color3.fromRGB(255, 220, 80), deco).CanCollide = false
	end
	local function rock(pos, s, color)
		if Decor.has("Rocks") then
			Decor.place("Rocks", CFrame.new(pos) * CFrame.Angles(0, rng:NextNumber() * 6.28, 0), deco, 0.55 * s)
			return
		end
		color = color or Color3.fromRGB(150, 150, 160)
		brick("Rock", Vector3.new(3, 2, 2.6) * s, CFrame.new(pos + Vector3.new(0, s, 0)) * CFrame.Angles(0, rng:NextNumber() * 3, 0), color, deco)
		brick("Rock", Vector3.new(1.8, 1.4, 1.8) * s, CFrame.new(pos + Vector3.new(0.6 * s, 2.4 * s, 0.2 * s)) * CFrame.Angles(0, rng:NextNumber() * 3, 0), color:Lerp(Color3.new(1, 1, 1), 0.15), deco)
	end
	local function bush(pos, s)
		if Decor.has("Bush") then
			Decor.place("Bush", CFrame.new(pos) * CFrame.Angles(0, rng:NextNumber() * 6.28, 0), deco, 0.6 * s)
			return
		end
		local g = Color3.fromRGB(70, 180, 60):Lerp(Color3.fromRGB(40, 130, 50), rng:NextNumber())
		brick("Bush", Vector3.new(3.6, 2.4, 3.2) * s, CFrame.new(pos + Vector3.new(0, 1.2 * s, 0)), g, deco)
		brick("Bush", Vector3.new(2.4, 1.6, 2.4) * s, CFrame.new(pos + Vector3.new(-0.4 * s, 2.9 * s, 0.2 * s)), g:Lerp(Color3.new(1, 1, 1), 0.12), deco)
		if rng:NextNumber() < 0.5 then
			brick("Berry", Vector3.new(0.6, 0.6, 0.6) * s, CFrame.new(pos + Vector3.new(1.2 * s, 2.2 * s, -1.3 * s)), Color3.fromRGB(255, 70, 90), deco)
		end
	end
	local function mushroom(pos)
		if Decor.has("Mushrooms") then
			Decor.place("Mushrooms", CFrame.new(pos) * CFrame.Angles(0, rng:NextNumber() * 6.28, 0), deco, 1.1 + rng:NextNumber() * 0.4)
			return
		end
		block("MushStem", Vector3.new(0.8, 1.4, 0.8), CFrame.new(pos + Vector3.new(0, 0.7, 0)), Color3.fromRGB(250, 240, 220), deco)
		brick("MushCap", Vector3.new(2.2, 0.8, 2.2), CFrame.new(pos + Vector3.new(0, 1.7, 0)), Color3.fromRGB(235, 60, 60), deco)
		block("MushDot", Vector3.new(0.4, 0.1, 0.4), CFrame.new(pos + Vector3.new(0.4, 2.12, 0.3)), Color3.new(1, 1, 1), deco)
	end
	-- start-area edges (outside the bases) and around the plaza
	local function free(x, z)
		for _, b in ipairs(Config.BASES) do                                         -- bases
			if math.abs(x - b.x) < Config.BASE_WIDTH / 2 + 3 and z > Config.BASE_Z - 3 and z < BACK + 6 then return false end
		end
		if math.abs(x) < Config.KICK_ZONE.halfX + 8 and z < Config.BASE_Z then return false end  -- kick zone
		if z < 10 then return false end                                              -- walkway along the walls
		if math.abs(z - ROAD_Z) < 6 and math.abs(x) < 294 then return false end    -- road
		if math.abs(x) < 46 and z > PZ - 10 and z < PZ + 30 then return false end   -- plaza, shops, board
		if math.abs(math.abs(x) - 120) < 16 and z > PZ - 4 then return false end     -- giant statues
		return true
	end
	for _ = 1, 340 do
		local x = (rng:NextNumber() * 2 - 1) * (W / 2 + 88)
		local z = 4 + rng:NextNumber() * (PZ + 36)
		if free(x, z) then
			local r = rng:NextNumber()
			local pos = Vector3.new(x, 0, z)
			if r < 0.5 and Decor.has("Flowers") then
				flower(pos) -- one smooth flower patch is already a little bed
			elseif r < 0.5 then
				for k = 1, rng:NextInteger(2, 5) do
					flower(pos + Vector3.new(rng:NextNumber() * 4 - 2, 0, rng:NextNumber() * 4 - 2))
				end
			elseif r < 0.7 then
				bush(pos, 0.8 + rng:NextNumber() * 0.8)
			elseif r < 0.82 then
				rock(pos, 0.7 + rng:NextNumber() * 0.9)
			elseif r < 0.9 then
				mushroom(pos)
			else
				local names = { "Tree", "Pine", "Bush" }
				decorProp(names[rng:NextInteger(1, 3)], CFrame.new(pos) * CFrame.Angles(0, rng:NextNumber() * 6, 0), deco, 1.1 + rng:NextNumber() * 0.9, "Tree")
			end
		end
	end

	-- the field's first world: flowers and bushes along the sides
	for _ = 1, 80 do
		local s = rng:NextNumber() < 0.5 and -1 or 1
		local pos = Vector3.new(s * (W / 2 + 4 + rng:NextNumber() * 60), FY, -(8 + rng:NextNumber() * 104))
		if rng:NextNumber() < 0.6 then
			flower(pos)
			if not Decor.has("Flowers") then
				flower(pos + Vector3.new(1.5, 0, 1))
			end
		else
			bush(pos, 1 + rng:NextNumber())
		end
	end

	-- ONE shared kick zone in the middle of the cliff edge; sand walls with grass block the rest
	do
		local KZ = Config.KICK_ZONE
		local ORANGE1, ORANGE2 = Color3.fromRGB(255, 150, 70), Color3.fromRGB(255, 196, 140)
		local cols, rows = math.floor(KZ.halfX * 2 / 4), math.floor((KZ.maxZ - KZ.minZ) / 4)
		for cx = 0, cols - 1 do
			for cz = 0, rows do
				local x = -KZ.halfX + 2 + cx * 4
				local z = KZ.minZ + 2 + cz * 4
				if z < KZ.maxZ + 1 then
					brick("KickZoneTile", Vector3.new(4, 0.3, 4), CFrame.new(x, 0.15, z), (cx + cz) % 2 == 0 and ORANGE1 or ORANGE2, deco).CanQuery = false
				end
			end
		end
		-- a white border and a dashed yellow arrow pointing at the field
		for _, sx in ipairs({ -1, 1 }) do
			brick("KickZoneEdge", Vector3.new(1, 0.5, KZ.maxZ - KZ.minZ + 1), CFrame.new(sx * (KZ.halfX + 0.5), 0.25, (KZ.minZ + KZ.maxZ) / 2), Color3.new(1, 1, 1), deco)
		end
		brick("KickZoneEdge", Vector3.new(KZ.halfX * 2 + 2, 0.5, 1), CFrame.new(0, 0.25, KZ.maxZ + 0.5), Color3.new(1, 1, 1), deco)
		local sign = brick("KickZoneSign", Vector3.new(20, 4, 0.8), CFrame.new(0, 9.5, KZ.maxZ + 1.4), Color3.fromRGB(212, 156, 84), deco)
		signText(sign, Enum.NormalId.Back, "KICK ZONE", Color3.fromRGB(212, 156, 84), Color3.fromRGB(255, 244, 214))
		for _, sx in ipairs({ -8, 8 }) do
			brick("KickZoneSignPost", Vector3.new(0.8, 9.5, 0.8), CFrame.new(sx, 4.75, KZ.maxZ + 1.4), Color3.fromRGB(170, 116, 58), deco)
		end

		-- sand walls with grass on top along the rest of the edge
		local SAND1, SAND2 = Color3.fromRGB(232, 196, 124), Color3.fromRGB(214, 174, 100)
		local EDGE = W / 2 + 100
		for _, side in ipairs({ -1, 1 }) do
			local x0 = KZ.halfX + 1
			while x0 < EDGE do
				local len = math.min(16, EDGE - x0)
				local h = 16 + rng:NextInteger(0, 3) * 3
				local cx = side * (x0 + len / 2)
				local depth = 12
				brick("SandWall", Vector3.new(len, h - FY, depth), CFrame.new(cx, (h + FY) / 2 - 0.5, -depth / 2 - 0.5), (rng:NextNumber() < 0.5) and SAND1 or SAND2, deco)
				brick("SandWallGrass", Vector3.new(len + 0.2, 3, depth + 1), CFrame.new(cx, h + 0.5, -depth / 2 - 0.5), LIME, deco)
				-- grass drips down the face that looks at the bases
				for _ = 1, rng:NextInteger(1, 3) do
					local dl = rng:NextInteger(2, 4)
					local dh = rng:NextInteger(2, 6)
					local off = rng:NextNumber() * (len - dl) - (len - dl) / 2
					brick("SandWallDrip", Vector3.new(dl, dh, 0.6), CFrame.new(cx + off, h - 1 - dh / 2, 0.1), LIME2, deco)
				end
				x0 = x0 + len
			end
			-- the walls turn the corner beside the kick zone so it looks like a gap in the cliff
			brick("SandWallSide", Vector3.new(4, 20 - FY, 12), CFrame.new(side * (KZ.halfX + 3), (20 + FY) / 2 - 0.5, -6.5), SAND2, deco)
			brick("SandWallSideGrass", Vector3.new(5, 3, 13), CFrame.new(side * (KZ.halfX + 3), 20.5, -6.5), LIME, deco)
		end
	end

	-- the kick gate: two big towers over the start of the field with a sign between them
	local gateZ = -70
	for _, sx in ipairs({ -1, 1 }) do
		for k = 0, 7 do
			local c = (k % 2 == 0) and Color3.fromRGB(255, 107, 26) or Color3.new(1, 1, 1)
			brick("KickGateTower", Vector3.new(10, 5, 10), CFrame.new(sx * (W / 2 + 10), FY + 2.5 + k * 5, gateZ), c, deco)
		end
		brick("KickGateCap", Vector3.new(14, 3, 14), CFrame.new(sx * (W / 2 + 10), FY + 41.5, gateZ), Color3.fromRGB(255, 220, 60), deco)
		local orb = block("KickGateOrb", Vector3.new(7, 7, 7), CFrame.new(sx * (W / 2 + 10), FY + 47, gateZ), Color3.fromRGB(255, 240, 150), deco, Enum.Material.Neon)
		orb.Shape = Enum.PartType.Ball
		local light = Instance.new("PointLight")
		light.Color = Color3.fromRGB(255, 210, 140)
		light.Range = 40
		light.Brightness = 2
		light.Parent = orb
	end
	local beam = brick("KickGateBeam", Vector3.new(W + 30, 3, 4), CFrame.new(0, FY + 36, gateZ), Color3.fromRGB(255, 220, 60), deco)
	beam.CanCollide = false
	-- a small wooden sign hanging from the beam on two ropes
	local sign = brick("KickGateSign", Vector3.new(36, 8, 1.2), CFrame.new(0, FY + 28, gateZ), WOOD, deco)
	sign.CanCollide = false
	brick("KickGateSignFrame", Vector3.new(38, 10, 0.9), CFrame.new(0, FY + 28, gateZ), WOOD2, deco).CanCollide = false
	for _, rx in ipairs({ -14, 14 }) do
		block("KickGateRope", Vector3.new(0.4, 4.5, 0.4), CFrame.new(rx, FY + 33.2, gateZ), Color3.fromRGB(110, 75, 40), deco).CanCollide = false
	end
	local ink = Color3.fromRGB(255, 244, 214)
	signText2(sign, Enum.NormalId.Back, "KICK ZOO", "HOW FAR CAN YOU KICK?", ink, WOOD)
	signText2(sign, Enum.NormalId.Front, "KICK ZOO", "GOOD LUCK!", ink, WOOD)
	for _, p in ipairs({ beam, sign }) do
		p.CanQuery = false
	end

	-- a coloured lane for every base, with glowing lights every 10 m and big distance numbers
	for i, b0 in ipairs(Config.BASES) do
		local b = { x = Config.PADS[i].X, color = b0.color }
		local lane = block("Lane", Vector3.new(7, 0.08, 116), CFrame.new(b.x, FY + 0.05, -60), b.color, deco)
		lane.Transparency = 0.35
		lane.CanCollide = false
		for d = 10, 110, 10 do
			for _, sx in ipairs({ -1, 1 }) do
				local l = block("LaneLight", Vector3.new(0.6, 0.5, 0.6), CFrame.new(b.x + sx * 3.9, FY + 0.25, -d), b.color:Lerp(Color3.new(1, 1, 1), 0.45), deco, Enum.Material.Neon)
				l.CanCollide = false
			end
			if d % 25 == 0 or d == 10 then
				local num = block("LaneNumber", Vector3.new(6, 0.1, 3.5), CFrame.new(b.x, FY + 0.1, -d), Color3.new(1, 1, 1), deco)
				num.Transparency = 1
				num.CanCollide = false
				local sg = Instance.new("SurfaceGui")
				sg.Face = Enum.NormalId.Top
				sg.LightInfluence = 0
				sg.PixelsPerStud = 20
				sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
				sg.Parent = num
				local t = Instance.new("TextLabel")
				t.Size = UDim2.fromScale(1, 1)
				t.BackgroundTransparency = 1
				t.Font = Enum.Font.LuckiestGuy
				t.TextScaled = true
				t.TextColor3 = Color3.new(1, 1, 1)
				t.Text = d .. "m"
				t.Rotation = 180
				t.Parent = sg
			end
		end
	end

	-- rivers: a stone bridge look (pillars + lanterns) and a waterfall on both sides
	for zi = 2, #Config.ZONES do
		local g0, g1 = Config.ZONES[zi - 1].to, Config.ZONES[zi].from
		local mid = -(g0 + g1) / 2
		for _, bx in ipairs({ -W / 4, W / 4 }) do
			for _, ez in ipairs({ -g0 - 0.5, -g1 + 0.5 }) do
				for _, sx in ipairs({ -7, 7 }) do
					brick("BridgePillar", Vector3.new(2, 7, 2), CFrame.new(bx + sx, FY + 1.5, ez), Color3.fromRGB(170, 170, 180), deco)
					local lamp = block("BridgeLamp", Vector3.new(1.6, 1.6, 1.6), CFrame.new(bx + sx, FY + 5.8, ez), Color3.fromRGB(255, 220, 140), deco, Enum.Material.Neon)
					local l = Instance.new("PointLight")
					l.Color = Color3.fromRGB(255, 200, 120)
					l.Range = 16
					l.Parent = lamp
				end
			end
		end
		for _, sx in ipairs({ -1, 1 }) do
			-- the waterfall pours down the face of the cliff wall into the river
			local EDGE = W / 2 + 100
			local x = sx * (EDGE - 0.6)
			local top = 35
			local h = top - (FY - 2)
			-- a sandy rock wall that the water runs down
			brick("WaterfallWall", Vector3.new(14, h + 1, 24), CFrame.new(sx * (EDGE + 7), (top + FY - 2) / 2 - 0.5, mid), Color3.fromRGB(226, 190, 120), deco)
			brick("WaterfallWallTop", Vector3.new(15, 2, 25), CFrame.new(sx * (EDGE + 7), top, mid), Color3.fromRGB(240, 210, 145), deco)
			local fall = block("Waterfall", Vector3.new(1.2, h, 14), CFrame.new(x, (top + FY - 2) / 2, mid), Color3.fromRGB(120, 200, 255), deco, Enum.Material.Glass)
			fall.Transparency = 0.2
			fall.CanCollide = false
			for k = 0, math.floor(h / 6) do
				local streak = block("WaterfallStreak", Vector3.new(0.4, 3, 1.2), CFrame.new(x - sx * 0.8, FY + 1 + k * 6, mid + ((k % 3) - 1) * 4), Color3.new(1, 1, 1), deco)
				streak.Transparency = 0.35
				streak.CanCollide = false
			end
			-- a little notch of water at the top of the cliff
			local lip = block("WaterfallLip", Vector3.new(8, 1.2, 14), CFrame.new(x + sx * 4, top + 0.6, mid), Color3.fromRGB(70, 160, 240), deco, Enum.Material.Glass)
			lip.Transparency = 0.15
			lip.CanCollide = false
			local spray = Instance.new("ParticleEmitter")
			spray.Texture = "rbxasset://textures/particles/smoke_main.dds"
			spray.Color = ColorSequence.new(Color3.new(1, 1, 1))
			spray.Size = NumberSequence.new(1.5, 3)
			spray.Transparency = NumberSequence.new(0.5, 1)
			spray.Lifetime = NumberRange.new(0.8, 1.2)
			spray.Rate = 10
			spray.Speed = NumberRange.new(6, 10)
			spray.Acceleration = Vector3.new(0, -20, 0)
			spray.EmissionDirection = Enum.NormalId.Bottom
			spray.Parent = fall
			local foam = block("Foam", Vector3.new(6, 1, 16), CFrame.new(x - sx * 3, FY - 1, mid), Color3.new(1, 1, 1), deco)
			foam.CanCollide = false
			local pe = Instance.new("ParticleEmitter")
			pe.Texture = "rbxasset://textures/particles/smoke_main.dds"
			pe.Color = ColorSequence.new(Color3.new(1, 1, 1))
			pe.Size = NumberSequence.new(3, 6)
			pe.Transparency = NumberSequence.new(0.4, 1)
			pe.Lifetime = NumberRange.new(1, 1.6)
			pe.Rate = 12
			pe.Speed = NumberRange.new(3, 6)
			pe.SpreadAngle = Vector2.new(60, 60)
			pe.Parent = foam
		end
	end

	-- every world gets its own touches on the sides
	local THEMES = {
		meadow = function(pos) -- jungle: giant leaves and vines
			brick("JungleLeaf", Vector3.new(7, 0.6, 3), CFrame.new(pos + Vector3.new(0, 4, 0)) * CFrame.Angles(0.4, rng:NextNumber() * 6, 0), Color3.fromRGB(40, 150, 60), deco)
			brick("JungleStalk", Vector3.new(0.8, 4, 0.8), CFrame.new(pos + Vector3.new(0, 2, 0)), Color3.fromRGB(70, 120, 40), deco)
		end,
		desert = function(pos)
			brick("Dune", Vector3.new(14, 3, 9), CFrame.new(pos + Vector3.new(0, 1.2, 0)) * CFrame.Angles(0, rng:NextNumber() * 6, 0), Color3.fromRGB(245, 215, 140), deco)
		end,
		snow = function(pos)
			brick("SnowMound", Vector3.new(9, 3, 8), CFrame.new(pos + Vector3.new(0, 1.2, 0)), Color3.fromRGB(250, 252, 255), deco)
			brick("Snowball", Vector3.new(3, 3, 3), CFrame.new(pos + Vector3.new(2, 3.6, 1)), Color3.new(1, 1, 1), deco)
		end,
		lava = function(pos)
			local pool = block("LavaPool", Vector3.new(10, 0.4, 8), CFrame.new(pos + Vector3.new(0, 0.2, 0)), Color3.fromRGB(255, 120, 20), deco, Enum.Material.Neon)
			pool.CanCollide = false
			brick("LavaRim", Vector3.new(12, 0.6, 10), CFrame.new(pos + Vector3.new(0, 0.1, 0)), Color3.fromRGB(70, 30, 25), deco)
		end,
		cosmic = function(pos)
			local orb = block("StarOrb", Vector3.new(3, 3, 3), CFrame.new(pos + Vector3.new(0, 8 + rng:NextNumber() * 10, 0)), Color3.fromRGB(200, 160, 255), deco, Enum.Material.Neon)
			orb.Shape = Enum.PartType.Ball
			orb.CanCollide = false
		end,
		crystal = function(pos)
			local c = block("CrystalSpike", Vector3.new(2, 7, 2), CFrame.new(pos + Vector3.new(0, 3, 0)) * CFrame.Angles(0.2, rng:NextNumber() * 6, 0.2), Color3.fromRGB(90, 240, 255), deco, Enum.Material.Neon)
			c.Transparency = 0.2
		end,
		thunder = function(pos)
			brick("StormRock", Vector3.new(6, 9, 6), CFrame.new(pos + Vector3.new(0, 4.5, 0)) * CFrame.Angles(0, rng:NextNumber() * 6, 0.15), Color3.fromRGB(80, 85, 110), deco)
			block("Spark", Vector3.new(0.6, 3, 0.6), CFrame.new(pos + Vector3.new(0, 10.5, 0)) * CFrame.Angles(0, 0, 0.4), Color3.fromRGB(255, 250, 120), deco, Enum.Material.Neon)
		end,
		ocean = function(pos)
			brick("Coral", Vector3.new(1.2, 4, 1.2), CFrame.new(pos + Vector3.new(0, 2, 0)), Color3.fromRGB(255, 110, 130), deco)
			brick("Coral", Vector3.new(1, 3, 1), CFrame.new(pos + Vector3.new(1.4, 1.5, 0.6)) * CFrame.Angles(0, 0, -0.4), Color3.fromRGB(255, 160, 80), deco)
			brick("Shell", Vector3.new(1.6, 0.6, 1.4), CFrame.new(pos + Vector3.new(-1.5, 0.3, 1)), Color3.fromRGB(255, 240, 220), deco)
		end,
		sun = function(pos)
			brick("SunPillar", Vector3.new(3, 10, 3), CFrame.new(pos + Vector3.new(0, 5, 0)), Color3.fromRGB(255, 210, 120), deco)
			block("SunGem", Vector3.new(2, 2, 2), CFrame.new(pos + Vector3.new(0, 11, 0)), Color3.fromRGB(255, 200, 40), deco, Enum.Material.Neon)
		end,
		void = function(pos)
			local o = block("VoidCube", Vector3.new(3, 3, 3), CFrame.new(pos + Vector3.new(0, 6 + rng:NextNumber() * 12, 0)) * CFrame.Angles(rng:NextNumber(), rng:NextNumber(), 0), Color3.fromRGB(180, 60, 255), deco, Enum.Material.Neon)
			o.CanCollide = false
		end,
	}
	for _, z in ipairs(Config.ZONES) do
		local fn = THEMES[z.id]
		if fn then
			local n = math.floor((z.to - z.from) / 16)
			for _ = 1, n do
				local s = rng:NextNumber() < 0.5 and -1 or 1
				fn(Vector3.new(s * (W / 2 + 6 + rng:NextNumber() * 70), FY, -(z.from + 6 + rng:NextNumber() * (z.to - z.from - 12))))
			end
		end
	end

	for _, p in ipairs(deco:GetDescendants()) do
		if p:IsA("BasePart") then
			p.Anchored = true
		end
	end
	deco.Parent = world or workspace
end

----------------------------------------------------------------------- data
local store = nil
pcall(function()
	store = DataStoreService:GetDataStore("KickZoo_v1")
end)

local profiles = {}

local function newProfile()
	return { money = 0, strength = 0, tlevel = 0, up = { slots = 0, luck = 0, meter = 0 }, zoo = {}, best = 0, treads = { basic = true }, pets = {}, balls = { classic = true }, ball = "classic", giants = {}, tread = 1, passes = {}, boosts = {}, receipts = {} }
end

-- the giant that walks next to you: the one you picked, or your best one.
-- p.guard == "" means every giant stays in your zoo pen.
local function guardOf(p)
	if p.guard == "" then
		return nil
	elseif p.guard and (p.giants[p.guard] or 0) > 0 then
		return p.guard
	end
	local bestId, bestIncome = nil, -1
	for id, n in pairs(p.giants) do
		local a = Config.ANIMAL_BY_ID[id]
		if a and n > 0 and a.income > bestIncome then
			bestId, bestIncome = id, a.income
		end
	end
	return bestId
end

-- the animals on your head plus your giant (it boosts you like GIANT_POWER animals)
local function worn(p)
	return Config.wornPets(p.pets, guardOf(p), p.zoo, p.giants)
end

-- potions that are still running: { luck = 2, money = 2, power = 1.5 }
local function activeBoosts(p)
	local now, out = os.time(), {}
	for kind, b in pairs(p.boosts or {}) do
		if type(b) == "table" and (b.t or 0) > now then
			out[kind] = b.m
		end
	end
	return out
end

local function storeMult(p, kind)
	return Config.storeMult(kind, p.passes, activeBoosts(p))
end

local function slotsOf(p)
	return Config.carrySlots(p.up.slots + Config.extraSlots(p.passes))
end

local function incomeOf(p)
	local total = 0
	local ref = Config.eggRef(p.zoo, p.giants)
	for id, n in pairs(p.zoo) do
		local a = Config.ANIMAL_BY_ID[id]
		if a then
			local _, inc = Config.statsFor(a, ref)
			total = total + inc * n
		end
	end
	for id, n in pairs(p.giants or {}) do
		local a = Config.ANIMAL_BY_ID[id]
		if a then
			local _, inc = Config.statsFor(a, ref)
			total = total + inc * Config.GIANT_INCOME * n
		end
	end
	return total * Config.incomeMult(worn(p)) * storeMult(p, "money") * Config.indexMult(p.zoo, p.giants)
		* Config.rebirthIncome(p.rebirths) * Config.friendMult(p.friends)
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

local function publish(player)
	local p = profiles[player]
	if not p then
		return
	end
	player:SetAttribute("Money", p.money)
	player:SetAttribute("Income", incomeOf(p))
	local badge = workspace:FindFirstChild("KickZooBadges") and workspace.KickZooBadges:FindFirstChild("Badge" .. tostring(player:GetAttribute("Base")))
	local rate = badge and badge:FindFirstChild("Rate", true)
	if rate then
		rate.Text = "$" .. Config.format(incomeOf(p)) .. "/s"
	end
	player:SetAttribute("Strength", p.strength)
	player:SetAttribute("TreadLevel", p.tlevel or 0)
	for k, v in pairs(p.up) do
		player:SetAttribute("Up_" .. k, v)
	end
	player:SetAttribute("Zoo", HttpService:JSONEncode(p.zoo))
	player:SetAttribute("Pets", HttpService:JSONEncode(p.pets))
	player:SetAttribute("Tread", p.tread)
	player:SetAttribute("Best", p.best)
	player:SetAttribute("Balls", HttpService:JSONEncode(p.balls))
	player:SetAttribute("Giants", HttpService:JSONEncode(p.giants))
	player:SetAttribute("Giant", guardOf(p))
	player:SetAttribute("Ball", p.ball)
	player:SetAttribute("AdminLuck", p.adminLuck or 1)
	player:SetAttribute("Passes", HttpService:JSONEncode(p.passes))
	player:SetAttribute("FreeClaimed", p.freeClaimed == true)
	player:SetAttribute("Rebirths", p.rebirths or 0)
	-- rebirth cost: the base price, or 30 minutes of your zoo's income if that is more
	player:SetAttribute("RebirthCost", math.max(Config.rebirthCost(p.rebirths or 0), incomeOf(p) / (storeMult(p, "money") * Config.friendMult(p.friends)) * Config.REBIRTH_MINUTES * 60))
	player:SetAttribute("Friends", p.friends or 0)
	player:SetAttribute("QuestI", p.quest and p.quest.i or 1)
	player:SetAttribute("QuestN", p.quest and p.quest.n or 0)
	player:SetAttribute("DailyLast", p.daily and p.daily.last or 0)
	player:SetAttribute("DailyStreak", p.daily and p.daily.streak or 0)
	local nowS, nowT = workspace:GetServerTimeNow(), os.time()
	for _, kind in ipairs({ "luck", "money", "power" }) do
		local b = p.boosts[kind]
		local on = type(b) == "table" and (b.t or 0) > nowT
		player:SetAttribute("BoostEnd_" .. kind, on and (nowS + b.t - nowT) or nil)
		player:SetAttribute("BoostMult_" .. kind, on and b.m or nil)
	end
	local ls = player:FindFirstChild("leaderstats")
	if ls then
		ls.Money.Value = math.floor(p.money)
		ls.Strength.Value = math.floor(p.strength)
		ls.Best.Value = math.floor(p.best)
	end
end

local function save(player)
	local p = profiles[player]
	if not (p and store and p.loaded) then
		return
	end
	local ok, err = pcall(function()
		store:SetAsync("u_" .. player.UserId, p)
	end)
	if not ok then
		warn("KickZoo save failed:", err)
	end
end

-- bases: every player gets a free one when they join
local baseOwner = {}   -- [base index] = player
local function baseOf(player)
	for i, plr in pairs(baseOwner) do
		if plr == player then
			return i
		end
	end
	return nil
end

-- a round profile picture with the owner's name and money per second, floating high over every base
local function baseBadge(i, player)
	local holder = workspace:FindFirstChild("KickZooBadges") or Instance.new("Folder")
	holder.Name = "KickZooBadges"
	holder.Parent = workspace
	local old = holder:FindFirstChild("Badge" .. i)
	if old then
		old:Destroy()
	end
	local anchor = Instance.new("Part")
	anchor.Name = "Badge" .. i
	anchor.Anchored, anchor.CanCollide, anchor.CanQuery, anchor.CanTouch = true, false, false, false
	anchor.Transparency = 1
	anchor.Size = Vector3.new(1, 1, 1)
	anchor.Position = Config.basePos(i, Vector3.new(0, 26, Config.BASE_DEPTH / 2))
	anchor.Parent = holder
	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.fromOffset(220, 190)
	bb.MaxDistance = 400
	bb.LightInfluence = 0
	bb.Parent = anchor
	local function text(name, y, h, color)
		local l = Instance.new("TextLabel")
		l.Name = name
		l.BackgroundTransparency = 1
		l.Size = UDim2.new(1, 0, 0, h)
		l.Position = UDim2.fromOffset(0, y)
		l.Font = Enum.Font.FredokaOne
		l.TextScaled = true
		l.TextColor3 = color
		l.Parent = bb
		local st = Instance.new("UIStroke")
		st.Thickness = 3
		st.Parent = l
		return l
	end
	if player then
		local ring = Instance.new("Frame")
		ring.Size = UDim2.fromOffset(96, 96)
		ring.AnchorPoint = Vector2.new(0.5, 0)
		ring.Position = UDim2.fromScale(0.5, 0)
		ring.BackgroundColor3 = Color3.fromRGB(25, 30, 45)
		ring.Parent = bb
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.new(1, 0)
		c.Parent = ring
		local st = Instance.new("UIStroke")
		st.Thickness = 5
		st.Color = Color3.fromRGB(255, 200, 40)
		st.Parent = ring
		local img = Instance.new("ImageLabel")
		img.BackgroundTransparency = 1
		img.Size = UDim2.fromScale(1, 1)
		img.Parent = ring
		local c2 = c:Clone()
		c2.Parent = img
		task.spawn(function()
			local ok, url = pcall(Players.GetUserThumbnailAsync, Players, player.UserId, Enum.ThumbnailType.HeadShot, Enum.ThumbnailSize.Size150x150)
			if ok then
				img.Image = url
			end
		end)
		text("Owner", 100, 40, Color3.new(1, 1, 1)).Text = player.DisplayName
		text("Rate", 142, 34, Color3.fromRGB(110, 255, 120)).Text = "$0/s"
	else
		text("Owner", 100, 44, Color3.new(1, 1, 1)).Text = "Empty Plot"
	end
end

for i in ipairs(Config.BASES) do
	baseBadge(i, nil)
end

local function setBaseSign(i, text)
	local sign = workspace.KickZooWorld.Bases:FindFirstChild("BaseSign" .. i)
	if sign then
		for _, g in ipairs(sign:GetChildren()) do
			local lbl = g:IsA("SurfaceGui") and g:FindFirstChild("Owner")
			if lbl then
				lbl.Text = text
			end
		end
	end
end

-- tells the clients which bases are still free (for the "walk in to claim" arrows)
local function markTaken(i, taken)
	local folder = workspace:FindFirstChild("KickZooWorld") and workspace.KickZooWorld:FindFirstChild("Bases")
	if folder then
		folder:SetAttribute("Taken" .. i, taken)
	end
end

-- players spawn on the plaza and claim a FREE base by walking into it
local function claimBase(player, i)
	if baseOwner[i] or player:GetAttribute("Base") then
		return
	end
	baseOwner[i] = player
	setBaseSign(i, string.upper(player.DisplayName) .. "'S BASE")
	baseBadge(i, player)
	markTaken(i, true)
	player:SetAttribute("Base", i)
	local p = profiles[player]
	buildBaseTreadmill(i, p and p.tread or 1)
end

Players.PlayerRemoving:Connect(function(player)
	local i = baseOf(player)
	if i then
		baseOwner[i] = nil
		setBaseSign(i, "FREE BASE")
		baseBadge(i, nil)
		markTaken(i, false)
		buildBaseTreadmill(i, 1)
	end
end)

Players.PlayerAdded:Connect(function(player)
	local ls = Instance.new("Folder")
	ls.Name = "leaderstats"
	local money = Instance.new("NumberValue")
	money.Name = "Money"
	money.Parent = ls
	local strength = Instance.new("NumberValue")
	strength.Name = "Strength"
	strength.Parent = ls
	local best = Instance.new("NumberValue")
	best.Name = "Best"
	best.Parent = ls
	ls.Parent = player

	local p = newProfile()
	if store then
		local ok, data = pcall(function()
			return store:GetAsync("u_" .. player.UserId)
		end)
		if ok and type(data) == "table" then
			p.money = tonumber(data.money) or 0
			p.best = tonumber(data.best) or 0
			p.strength = tonumber(data.strength) or 0
			p.tlevel = tonumber(data.tlevel) or 0
			-- one treadmill you upgrade (older saves owned several: keep the best one)
			p.tread = math.clamp(tonumber(data.tread) or 1, 1, #Config.TREADMILLS)
			if type(data.treads) == "table" then
				for idx, t in ipairs(Config.TREADMILLS) do
					if data.treads[t.id] then
						p.tread = math.max(p.tread, idx)
					end
				end
			end
			if type(data.giants) == "table" then
				for id, n in pairs(data.giants) do
					if Config.ANIMAL_BY_ID[id] then
						p.giants[id] = tonumber(n) or 0
					end
				end
			end
			if type(data.guard) == "string" and (data.guard == "" or Config.ANIMAL_BY_ID[data.guard]) then
				p.guard = data.guard
			end
			if type(data.balls) == "table" then
				for id, v in pairs(data.balls) do
					if Config.BALL_BY_ID[id] and v then
						p.balls[id] = true
					end
				end
			end
			if type(data.ball) == "string" and p.balls[data.ball] then
				p.ball = data.ball
			end
			if type(data.up) == "table" then
				for k in pairs(p.up) do
					p.up[k] = tonumber(data.up[k]) or 0
				end
			end
			if type(data.zoo) == "table" then
				for id, n in pairs(data.zoo) do
					if Config.ANIMAL_BY_ID[id] then
						p.zoo[id] = tonumber(n) or 0
					end
				end
			end
			p.freeClaimed = data.freeClaimed == true
			p.rebirths = math.max(0, math.floor(tonumber(data.rebirths) or 0))
			if type(data.gifts) == "table" and tonumber(data.gifts.day) and type(data.gifts.taken) == "table" then
				p.gifts = { day = tonumber(data.gifts.day), taken = {} }
				for k, v in pairs(data.gifts.taken) do
					if v then
						p.gifts.taken[tostring(k)] = true
						if p.gifts.day == math.floor(os.time() / 86400) and Config.GIFTS[tonumber(k) or 0] then
							player:SetAttribute("Gift" .. tostring(k), true)
						end
					end
				end
			end
			if type(data.daily) == "table" then
				p.daily = { last = tonumber(data.daily.last) or 0, streak = tonumber(data.daily.streak) or 0 }
			end
			if type(data.quest) == "table" then
				p.quest = { i = math.max(1, tonumber(data.quest.i) or 1), n = tonumber(data.quest.n) or 0 }
			end
			if type(data.codes) == "table" then
				p.codes = {}
				for k, v in pairs(data.codes) do
					if type(k) == "string" and v then
						p.codes[k] = true
					end
				end
			end
			if type(data.passes) == "table" then
				for id, v in pairs(data.passes) do
					if Config.STORE_BY_ID[id] and v then
						p.passes[id] = true
					end
				end
			end
			if type(data.boosts) == "table" then
				for kind, b in pairs(data.boosts) do
					if type(b) == "table" and tonumber(b.t) and tonumber(b.m) then
						p.boosts[kind] = { t = tonumber(b.t), m = tonumber(b.m) }
					end
				end
			end
			if type(data.receipts) == "table" then
				for _, r in ipairs(data.receipts) do
					table.insert(p.receipts, tostring(r))
				end
			end
			if type(data.pets) == "table" then
				for _, id in ipairs(data.pets) do
					if type(id) == "string" and #p.pets < slotsOf(p) and countIn(p.pets, id) < (p.zoo[id] or 0) then
						table.insert(p.pets, id)
					end
				end
			end
		end
		p.loaded = ok
	end
	profiles[player] = p
	if Config.ADMINS[player.UserId] or RunService:IsStudio() then
		player:SetAttribute("IsAdmin", true)
	end
	-- no base yet: the player spawns on the plaza and walks into a free base to claim it
	publish(player)
end)

task.spawn(function()
	while true do
		task.wait(0.25)
		for _, player in ipairs(Players:GetPlayers()) do
			if profiles[player] and not player:GetAttribute("Base") then
				local char = player.Character
				local root = char and char:FindFirstChild("HumanoidRootPart")
				local i = root and Config.baseAt(root.Position)
				if i and not baseOwner[i] then
					claimBase(player, i)
					publish(player)
				end
			end
		end
	end
end)

Players.PlayerRemoving:Connect(function(player)
	save(player)
	profiles[player] = nil
end)

game:BindToClose(function()
	for _, player in ipairs(Players:GetPlayers()) do
		save(player)
	end
end)

-- treadmills: Strength while you run on your own base's treadmill
local function onTreadmill(player)
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	local i = player:GetAttribute("Base")
	local t = i and treadmills[i]
	if not root or not t then
		return false
	end
	local lp = t.cf:PointToObjectSpace(root.Position)
	return math.abs(lp.X) < 2.9 and math.abs(lp.Z) < 5.4 and lp.Y > 0 and lp.Y < 7
end

task.spawn(function()
	while true do
		task.wait(1)
		for player, p in pairs(profiles) do
			if onTreadmill(player) then
				local gain = (Config.TREADMILLS[p.tread] or Config.TREADMILLS[1]).gain
				p.reps = (p.reps or 0) + 1
				p.strength = p.strength + gain
				-- every 5 reps: LEVEL UP with a bonus of 5 more reps
				if p.reps % 5 == 0 then
					local bonus = gain * 5
					p.strength = p.strength + bonus
					p.tlevel = (p.tlevel or 0) + 1
					player:SetAttribute("TreadLevel", p.tlevel)
					LevelUpFx:FireClient(player, bonus)
				end
				player:SetAttribute("TreadReps", p.reps)
				player:SetAttribute("Strength", p.strength)
			else
				p.reps = 0
				player:SetAttribute("TreadReps", 0)
			end
		end
	end
end)

upgradeTreadmill = function(player, i)
	local p = profiles[player]
	if not p or player:GetAttribute("Base") ~= i or baseOwner[i] ~= player then
		return false
	end
	local nextT = Config.TREADMILLS[p.tread + 1]
	if not nextT or p.money < nextT.cost then
		return false
	end
	p.money = p.money - nextT.cost
	p.tread = p.tread + 1
	buildBaseTreadmill(i, p.tread)
	publish(player)
	return true
end

-- income tick + autosave
task.spawn(function()
	local t = 0
	while true do
		task.wait(1)
		t = t + 1
		for player, p in pairs(profiles) do
			p.money = p.money + incomeOf(p)
			publish(player)
			if t % 60 == 0 then
				task.spawn(save, player)
			end
		end
	end
end)

----------------------------------------------------------------------- kick
local lastKick = {}

-- the pad grows big while you kick from it, then shrinks back
growPad = function(i)
	local pp = padParts[i]
	if not pp or pp.busy then
		return
	end
	pp.busy = true
	local info = TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
	TweenService:Create(pp.pad, info, { Size = Vector3.new(0.6, 11, 11), Color = Color3.fromRGB(255, 214, 10) }):Play()
	TweenService:Create(pp.ring, info, { Size = Vector3.new(0.4, 12.4, 12.4) }):Play()
	task.delay(2.6, function()
		local back = TweenInfo.new(0.5, Enum.EasingStyle.Quad)
		TweenService:Create(pp.pad, back, { Size = Vector3.new(0.6, 7, 7), Color = Config.BASES[i].color }):Play()
		TweenService:Create(pp.ring, back, { Size = Vector3.new(0.4, 8.4, 8.4) }):Play()
		task.wait(0.5)
		pp.busy = false
	end)
end

local function rollAnimal(zone, luck)
	local pool = {}
	for _, a in ipairs(Config.ANIMALS) do
		if a.zone == zone.id then
			table.insert(pool, a)
		end
	end
	table.sort(pool, function(a, b)
		return a.odds > b.odds
	end)
	for _, a in ipairs(pool) do
		if math.random() < luck / a.odds then
			return a
		end
	end
	return pool[#pool]
end

local afterKick = {}   -- functions(player, result) run after every kick (quests)
local function doKick(player, power)
	local p = profiles[player]
	if not p or type(power) ~= "number" or power ~= power then
		return nil
	end
	local now = os.clock()
	if lastKick[player] and now - lastKick[player] < Config.KICK_COOLDOWN then
		return nil
	end
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	if not root then
		return nil
	end
	local pos = root.Position
	local padIndex = Config.padAt(pos)
	if not padIndex then
		return nil
	end
	lastKick[player] = now
	growPad(padIndex)

	power = math.clamp(power, 0, 1)
	local ball = Config.BALL_BY_ID[p.ball] or Config.BALLS[1]
	local dist, perfect = Config.kickDistance(power, p.strength, worn(p))
	dist = math.clamp(dist * ball.dist * storeMult(p, "power") * Config.rebirthPower(p.rebirths), 6, Config.MAX_DISTANCE)
	local zone = Config.zoneAt(dist)
	if dist > zone.to - 2 then
		dist = zone.to - 2 -- never land in the river between two worlds
	end
	local luck = Config.totalLuck(p.up.luck, worn(p)) * ball.luck * (p.adminLuck or 1) * storeMult(p, "luck")
	local animal
	if p.forceNext and Config.ANIMAL_BY_ID[p.forceNext] then
		animal = Config.ANIMAL_BY_ID[p.forceNext]
		p.forceNext = nil
		player:SetAttribute("ForceNext", nil)
		for _, z in ipairs(Config.ZONES) do
			if z.id == animal.zone then
				dist = math.max(dist, math.min(z.from + 20, z.to - 5))
			end
		end
	else
		animal = rollAnimal(zone, luck)
	end
	local giantLuck = luck * (Config.petEffects(worn(p)).abilities.rebirth and 3 or 1)
	local isGiant = p.forceGiant or math.random() < Config.giantChance(giantLuck)
	p.forceGiant = nil
	player:SetAttribute("ForceGiant", nil)
	local isNew = (p.zoo[animal.id] or 0) == 0
	local gained = Config.petEffects(worn(p)).abilities.rainbow and 2 or 1
	if isGiant then
		isNew = (p.giants[animal.id] or 0) == 0
		p.giants[animal.id] = (p.giants[animal.id] or 0) + 1
	else
		p.zoo[animal.id] = (p.zoo[animal.id] or 0) + gained
	end
	p.best = math.max(p.best, dist)

	local result = {
		dist = dist,
		perfect = perfect,
		animal = animal.id,
		isNew = isNew,
		count = isGiant and p.giants[animal.id] or p.zoo[animal.id],
		gained = gained,
		giant = isGiant,
		style = Config.kickStyle(power, perfect),
		fromX = pos.X,
		fromZ = pos.Z,
		landX = math.clamp(pos.X + (math.random() - 0.5) * 10, -Config.FIELD_WIDTH / 2 + 4, Config.FIELD_WIDTH / 2 - 4),
		ball = ball.id,
		odds = animal.odds,
	}
	-- money from the new animal starts when the ball lands
	task.delay(Config.flightTime(dist) + 0.4, function()
		publish(player)
	end)
	for _, other in ipairs(Players:GetPlayers()) do
		if other ~= player then
			KickFx:FireClient(other, player, result)
		end
	end
	-- rare catch: tell the whole server (after the ball lands)
	if animal.odds >= 25 or isGiant then
		AnnounceFx:FireAllClients(player.DisplayName, animal.id, isGiant and math.floor(animal.odds / Config.GIANT_CHANCE) or result.odds, Config.flightTime(dist) + 0.5, isGiant)
	end
	return result
end
KickFn.OnServerInvoke = function(player, power)
	local result = doKick(player, power)
	if result then
		for _, f in ipairs(afterKick) do
			pcall(f, player, result)
		end
	end
	return result
end

BuyFn.OnServerInvoke = function(player, id)
	local p = profiles[player]
	local u = Config.UPGRADE_BY_ID[id]
	if not p or not u then
		return false
	end
	local level = p.up[id]
	if level >= u.max then
		return false
	end
	local cost = u.cost(level)
	if p.money < cost then
		return false
	end
	p.money = p.money - cost
	p.up[id] = level + 1
	publish(player)
	return true
end

-- balls: buy one, or equip one you own
BallFn.OnServerInvoke = function(player, id)
	local p = profiles[player]
	local b = type(id) == "string" and Config.BALL_BY_ID[id]
	if not p or not b then
		return false
	end
	if not p.balls[id] then
		if p.money < b.cost then
			return false, "money"
		end
		p.money = p.money - b.cost
		p.balls[id] = true
	end
	p.ball = id
	publish(player)
	return true
end

-- giants: follow you (id) or stay in your zoo pen (nil)
GuardFn.OnServerInvoke = function(player, id)
	local p = profiles[player]
	if not p then
		return false
	end
	if id == nil then
		p.guard = ""
	elseif type(id) == "string" and (p.giants[id] or 0) > 0 then
		p.guard = id
	else
		return false
	end
	publish(player)
	return true
end

-- admin panel (only for the game's admins and in Studio)
AdminFn.OnServerInvoke = function(player, action, arg)
	local p = profiles[player]
	if not p or not player:GetAttribute("IsAdmin") then
		return false
	end
	if action == "give" and Config.ANIMAL_BY_ID[arg] then
		p.zoo[arg] = (p.zoo[arg] or 0) + 1
	elseif action == "luck" and type(arg) == "number" then
		p.adminLuck = math.clamp(arg, 1, 100000)
	elseif action == "next" and (arg == nil or Config.ANIMAL_BY_ID[arg]) then
		p.forceNext = arg
		player:SetAttribute("ForceNext", arg)
	elseif action == "giantnext" then
		p.forceGiant = true
		player:SetAttribute("ForceGiant", true)
	elseif action == "givegiant" and Config.ANIMAL_BY_ID[arg] then
		p.giants[arg] = (p.giants[arg] or 0) + 1
	elseif action == "money" then
		p.money = p.money + math.max(1000000, p.money * 9)
	elseif action == "strength" then
		p.strength = p.strength + math.max(1000, p.strength * 4)
	elseif action == "reset" then
		local keepAdmin = p.adminLuck
		local fresh = newProfile()
		fresh.loaded = p.loaded
		fresh.adminLuck = keepAdmin
		profiles[player] = fresh
		p = fresh
		local base = player:GetAttribute("Base")
		if base and baseOwner[base] == player then
			buildBaseTreadmill(base, 1)
		end
	else
		return false
	end
	publish(player)
	return true
end

-- carry an animal from your zoo (it rides on your head and gives its power)
CarryFn.OnServerInvoke = function(player, id)
	local p = profiles[player]
	if not p or type(id) ~= "string" or not Config.ANIMAL_BY_ID[id] then
		return false
	end
	if #p.pets >= slotsOf(p) then
		return false, "full"
	end
	if countIn(p.pets, id) >= (p.zoo[id] or 0) then
		return false, "none"
	end
	table.insert(p.pets, id)
	publish(player)
	return true
end

-- put down one animal (id) or all of them (nil)
DropFn.OnServerInvoke = function(player, id)
	local p = profiles[player]
	if not p then
		return false
	end
	if id == nil then
		table.clear(p.pets)
	else
		for i = #p.pets, 1, -1 do
			if p.pets[i] == id then
				table.remove(p.pets, i)
				break
			end
		end
	end
	publish(player)
	return true
end

-------------------------------------------------------------------- Robux store
do
	local StoreFx = Instance.new("RemoteEvent")
	StoreFx.Name = "StoreFx"
	StoreFx.Parent = remotes

	-- the animals an egg can hatch: worlds you have reached, plus the next one
	local function eggAnimal(p, kind)
		local reach = 1
		for i, z in ipairs(Config.ZONES) do
			if p.best >= z.from then
				reach = i
			end
		end
		reach = math.min(reach + 1, #Config.ZONES)
		local allowed, pool, best = {}, {}, nil
		for i = 1, reach do
			allowed[Config.ZONES[i].id] = true
		end
		for _, a in ipairs(Config.ANIMALS) do
			if allowed[a.zone] then
				if a.odds >= 8 then
					table.insert(pool, a)
				end
				if not best or a.odds > best.odds then
					best = a
				end
			end
		end
		if kind == "secret" or #pool == 0 then
			return best
		end
		return pool[math.random(#pool)]
	end

	local function grant(player, item)
		local hatched = nil
		local p = profiles[player]
		if not p then
			return false
		end
		if item.kind == "pass" then
			p.passes[item.id] = true
		elseif item.boost then
			local now = os.time()
			local b = p.boosts[item.boost]
			local running = type(b) == "table" and (b.t or 0) > now
			p.boosts[item.boost] = {
				m = math.max(item.mult, running and b.m or 1),
				t = (running and b.t or now) + Config.BOOST_SECS,
			}
		elseif item.egg == "giant" then
			p.forceGiant = true
			player:SetAttribute("ForceGiant", true)
		elseif item.egg then
			local a = eggAnimal(p, item.egg)
			p.forceNext = a and a.id
			player:SetAttribute("ForceNext", p.forceNext)
		elseif item.cash then
			p.money = p.money + math.max(item.minCash, incomeOf(p) * item.cash)
		elseif item.strength then
			p.strength = p.strength + math.max(item.minStrength, p.strength * item.strength)
		elseif item.kind == "free" then
			if p.freeClaimed then
				return false
			end
			p.freeClaimed = true
			p.zoo[item.animal] = (p.zoo[item.animal] or 0) + 1
		elseif item.hatch then
			hatched = {}
			for _ = 1, item.hatch do
				local a = Config.rollEgg(math.random())
				if a.eggGiant then
					p.giants[a.id] = (p.giants[a.id] or 0) + 1
				else
					p.zoo[a.id] = (p.zoo[a.id] or 0) + 1
				end
				table.insert(hatched, a.id)
			end
		end
		publish(player)
		StoreFx:FireClient(player, item.id, hatched)
		task.spawn(save, player)
		return true
	end

	local byProduct, byPass = {}, {}
	for _, it in ipairs(Config.STORE) do
		if it.kind == "pass" and it.passId ~= 0 then
			byPass[it.passId] = it
		elseif it.kind == "product" and it.productId ~= 0 then
			byProduct[it.productId] = it
		end
	end

	-- returns true when given (test item in Studio), "prompt" when the client should open the Robux prompt
	StoreFn.OnServerInvoke = function(player, id)
		local item = Config.STORE_BY_ID[id]
		local p = profiles[player]
		if not item or not p then
			return false
		end
		if item.kind == "pass" and p.passes[item.id] then
			return false, "owned"
		end
		if item.kind == "free" then
			return grant(player, item), "free"
		end
		local realId = item.kind == "pass" and item.passId or item.productId
		if realId ~= 0 then
			return "prompt", realId
		end
		if RunService:IsStudio() then
			return grant(player, item), "test"
		end
		return false, "soon"
	end

	MarketplaceService.ProcessReceipt = function(info)
		local player = Players:GetPlayerByUserId(info.PlayerId)
		local item = byProduct[info.ProductId]
		local p = player and profiles[player]
		if not item or not p or not p.loaded then
			return Enum.ProductPurchaseDecision.NotProcessedYet
		end
		local rid = tostring(info.PurchaseId)
		if table.find(p.receipts, rid) then
			return Enum.ProductPurchaseDecision.PurchaseGranted
		end
		table.insert(p.receipts, rid)
		while #p.receipts > 30 do
			table.remove(p.receipts, 1)
		end
		grant(player, item)
		local ok = pcall(function()
			store:SetAsync("u_" .. player.UserId, p)
		end)
		if not ok and store then
			return Enum.ProductPurchaseDecision.NotProcessedYet
		end
		return Enum.ProductPurchaseDecision.PurchaseGranted
	end

	MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player, passId, bought)
		local item = byPass[passId]
		if bought and item then
			grant(player, item)
		end
	end)

	-- passes bought on the website: check when you join
	local function checkPasses(player)
		for passId, item in pairs(byPass) do
			local ok, owns = pcall(MarketplaceService.UserOwnsGamePassAsync, MarketplaceService, player.UserId, passId)
			local p = profiles[player]
			if ok and owns and p and not p.passes[item.id] then
				p.passes[item.id] = true
				publish(player)
			end
		end
	end
	Players.PlayerAdded:Connect(function(player)
		for _ = 1, 50 do
			if profiles[player] then
				break
			end
			task.wait(0.2)
		end
		checkPasses(player)
	end)
end

------------------------------------------------- come-back rewards, quests, rebirth
do
	local ExtrasFn = Instance.new("RemoteFunction")
	ExtrasFn.Name = "ExtrasFn"
	ExtrasFn.Parent = remotes

	local function today()
		return math.floor(os.time() / 86400)
	end

	-- gives one reward table from Config (cash / strength / boost); returns what was given
	local function give(p, r)
		local got = {}
		if r.cash then
			-- based on your zoo, not on money potions / friends (no doubling tricks)
			local base = incomeOf(p) / (storeMult(p, "money") * Config.friendMult(p.friends))
			got.cash = Config.rewardCash(r, base)
			p.money = p.money + got.cash
		end
		if r.strength then
			got.strength = Config.rewardStrength(r, p.strength)
			p.strength = p.strength + got.strength
		end
		if r.boost then
			local now = os.time()
			local b = p.boosts[r.boost]
			local running = type(b) == "table" and (b.t or 0) > now
			if running and b.m > r.mult then
				got.boost = nil -- a stronger potion is running: keep it as it is
			else
				p.boosts[r.boost] = { m = r.mult, t = (running and b.m == r.mult and b.t or now) + r.secs }
				got.boost = r.boost
			end
		end
		return got
	end

	local joined = {}   -- [player] = os.clock() when they joined (for play-time gifts)
	-- gifts taken today (saved, so leaving and coming back doesn't give them again)
	local function giftsOf(player, p)
		if not p.gifts or p.gifts.day ~= today() then
			p.gifts = { day = today(), taken = {} }
			for i in ipairs(Config.GIFTS) do
				player:SetAttribute("Gift" .. i, nil)
			end
		end
		return p.gifts.taken
	end

	local function finish(player)
		publish(player)
		task.spawn(save, player)
	end

	ExtrasFn.OnServerInvoke = function(player, action, arg)
		local p = profiles[player]
		if not p then
			return false
		end
		if action == "daily" then
			p.daily = p.daily or { last = 0, streak = 0 }
			local d = today()
			if p.daily.last >= d then
				return false, "come back tomorrow"
			end
			local streak = (p.daily.last == d - 1) and p.daily.streak + 1 or 1
			if streak > #Config.DAILY then
				streak = 1
			end
			p.daily = { last = d, streak = streak }
			local got = give(p, Config.DAILY[streak])
			finish(player)
			return true, got
		elseif action == "gift" then
			local i = tonumber(arg)
			local g = i and Config.GIFTS[i]
			local taken = giftsOf(player, p)
			if not g or taken[tostring(i)] or os.clock() - (joined[player] or os.clock()) < g.mins * 60 - 2 then
				return false
			end
			taken[tostring(i)] = true
			player:SetAttribute("Gift" .. i, true)
			local got = give(p, g)
			finish(player)
			return true, got
		elseif action == "quest" then
			p.quest = p.quest or { i = 1, n = 0 }
			local q = Config.quest(p.quest.i)
			if p.quest.n < q.goal then
				return false
			end
			local got = give(p, q)
			p.quest = { i = p.quest.i + 1, n = 0 }
			finish(player)
			return true, got
		elseif action == "code" then
			local code = type(arg) == "string" and string.upper((arg:gsub("%s", ""))) or ""
			local r = Config.CODES[code]
			p.codes = p.codes or {}
			if not r then
				return false, "Wrong code"
			elseif p.codes[code] then
				return false, "Already used"
			end
			p.codes[code] = true
			local got = give(p, r)
			finish(player)
			return true, got, r.text
		elseif action == "rebirth" then
			local n = p.rebirths or 0
			if p.money < (player:GetAttribute("RebirthCost") or Config.rebirthCost(n)) then
				return false
			end
			p.rebirths = n + 1
			p.money = 0
			p.strength = 0
			finish(player)
			AnnounceFx:FireAllClients(player.DisplayName, "__rebirth", p.rebirths, 0, false)
			return true, { rebirths = p.rebirths }
		end
		return false
	end

	-- quests count what you do with every kick
	table.insert(afterKick, function(player, result)
		local p = profiles[player]
		if result and p then
			p.quest = p.quest or { i = 1, n = 0 }
			local q = Config.quest(p.quest.i)
			local n = p.quest.n
			if q.kind == "kicks" then
				n = n + 1
			elseif q.kind == "perfect" and result.perfect then
				n = n + 1
			elseif q.kind == "new" and result.isNew then
				n = n + 1
			elseif q.kind == "rare" and (result.odds or 0) >= 25 then
				n = n + 1
			elseif q.kind == "dist" then
				n = math.max(n, math.floor(result.dist))
			end
			p.quest.n = math.min(n, q.goal)
			player:SetAttribute("QuestN", p.quest.n)
		end
	end)

	-- friends playing together earn more
	local friendCache = {}   -- ["small:big"] = true/false
	local function areFriends(a, b)
		local key = math.min(a.UserId, b.UserId) .. ":" .. math.max(a.UserId, b.UserId)
		if friendCache[key] == nil then
			local ok, yes = pcall(function()
				return a:IsFriendsWith(b.UserId)
			end)
			friendCache[key] = ok and yes == true
		end
		return friendCache[key]
	end
	local counting = false
	local function countFriends()
		if counting then
			return
		end
		counting = true
		local list = Players:GetPlayers()
		for _, a in ipairs(list) do
			local pa = profiles[a]
			if pa then
				local n = 0
				for _, b in ipairs(list) do
					if a ~= b and areFriends(a, b) then
						n = n + 1
					end
				end
				pa.friends = n
				a:SetAttribute("Friends", n)
			end
		end
		counting = false
	end

	Players.PlayerAdded:Connect(function(player)
		joined[player] = os.clock()
		player:SetAttribute("JoinedAt", workspace:GetServerTimeNow())
		task.delay(3, countFriends)
	end)
	for _, player in ipairs(Players:GetPlayers()) do
		joined[player] = os.clock()
		player:SetAttribute("JoinedAt", workspace:GetServerTimeNow())
	end
	Players.PlayerRemoving:Connect(function(player)
		joined[player] = nil
		task.delay(1, countFriends)
	end)

	-- the lobby leaderboard: longest kicks ever (falls back to this server's players)
	local board = Instance.new("Model")
	board.Name = "Leaderboard"
	local PZ = Config.PLAZA_Z
	local boardCF = CFrame.new(0, 9, PZ + 26)
	local panel = block("Board", Vector3.new(30, 16, 1.2), boardCF, Color3.fromRGB(40, 36, 60), board)
	block("BoardFrame", Vector3.new(32, 18, 0.8), boardCF * CFrame.new(0, 0, 0.6), Color3.fromRGB(255, 200, 40), board)
	for _, x in ipairs({ -13, 13 }) do
		block("BoardLeg", Vector3.new(1.6, 9, 1.6), CFrame.new(x, 4.5, PZ + 26.8), Color3.fromRGB(150, 62, 24), board)
	end
	board.Parent = workspace:FindFirstChild("KickZooWorld") or workspace
	local sg = Instance.new("SurfaceGui")
	sg.Face = Enum.NormalId.Front
	sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	sg.PixelsPerStud = 30
	sg.LightInfluence = 0
	sg.Parent = panel
	local title = Instance.new("TextLabel")
	title.Size = UDim2.new(0.9, 0, 0.13, 0)
	title.Position = UDim2.new(0.05, 0, 0.03, 0)
	title.BackgroundTransparency = 1
	title.Font = Enum.Font.LuckiestGuy
	title.TextScaled = true
	title.TextColor3 = Color3.fromRGB(255, 220, 60)
	title.Text = "🏆 LONGEST KICKS 🏆"
	title.Parent = sg
	local rows = {}
	for i = 1, 10 do
		local t = Instance.new("TextLabel")
		t.Size = UDim2.new(0.92, 0, 0.075, 0)
		t.Position = UDim2.new(0.06, 0, 0.19 + (i - 1) * 0.078, 0)
		t.BackgroundTransparency = 1
		t.Font = Enum.Font.FredokaOne
		t.TextScaled = true
		t.TextXAlignment = Enum.TextXAlignment.Left
		t.TextColor3 = i == 1 and Color3.fromRGB(255, 215, 0) or i == 2 and Color3.fromRGB(220, 225, 235) or i == 3 and Color3.fromRGB(230, 150, 80) or Color3.new(1, 1, 1)
		t.Text = ""
		t.Parent = sg
		rows[i] = t
	end

	local ods = nil
	pcall(function()
		ods = DataStoreService:GetOrderedDataStore("KickZooBest_v1")
	end)
	local names = {}
	local function nameOf(userId)
		if names[userId] then
			return names[userId]
		end
		local ok, n = pcall(function()
			return Players:GetNameFromUserIdAsync(userId)
		end)
		names[userId] = ok and n or "Player"
		return names[userId]
	end

	local function refresh()
		local list = {}
		local ok = false
		if ods then
			ok = pcall(function()
				local page = ods:GetSortedAsync(false, 10):GetCurrentPage()
				for _, e in ipairs(page) do
					table.insert(list, { name = nameOf(tonumber(e.key:match("%d+")) or 0), v = e.value })
				end
			end)
		end
		if not ok or #list == 0 then
			list = {}
			for player, p in pairs(profiles) do
				if p.best >= 1 then
					table.insert(list, { name = player.DisplayName, v = math.floor(p.best) })
				end
			end
			table.sort(list, function(a, b)
				return a.v > b.v
			end)
		end
		for i = 1, 10 do
			local e = list[i]
			rows[i].Text = e and string.format("%d. %s  -  %s m", i, e.name, Config.format(e.v))
				or (i == 1 and #list == 0 and "Kick a ball to get on the board!" or string.format("%d. ---", i))
		end
	end

	local written = {}
	local function writeBest(player)
		local p = profiles[player]
		if ods and p and p.loaded and math.floor(p.best) > (written[player.UserId] or 0) then
			written[player.UserId] = math.floor(p.best)
			pcall(function()
				ods:SetAsync("u_" .. player.UserId, math.floor(p.best))
			end)
		end
	end
	Players.PlayerRemoving:Connect(writeBest)
	task.spawn(function()
		while true do
			for player in pairs(profiles) do
				writeBest(player)
			end
			refresh()
			task.wait(60)
		end
	end)
end
