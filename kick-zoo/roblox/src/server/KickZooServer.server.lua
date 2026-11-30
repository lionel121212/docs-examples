-- Kick Zoo server: builds the field, owns the economy, rolls animals, saves data.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")

local Shared = ReplicatedStorage:WaitForChild("KickZoo")
local Config = require(Shared.Config)
local ModelData = require(Shared.ModelData)
local BlockRig = require(Shared.BlockRig)
local HouseData = require(Shared.HouseData)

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
	gui.PixelsPerStud = 40
	gui.Parent = part
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	if bg then
		label.BackgroundColor3 = bg
		label.BackgroundTransparency = 0
	else
		label.BackgroundTransparency = 1
	end
	label.TextColor3 = fg
	label.Font = Enum.Font.FredokaOne
	label.TextScaled = true
	label.Text = text
	label.Parent = gui
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 3
	stroke.Color = Color3.fromRGB(27, 42, 74)
	stroke.Parent = label
	return label
end

-- treadmills: a row on the left of the start area, the runner faces down the field
local treadmills = {}
local buyTreadmill -- defined with the economy below
local function buildTreadmills(world)
	local folder = Instance.new("Folder")
	folder.Name = "Treadmills"
	folder.Parent = world
	local title = block("TreadSign", Vector3.new(30, 4, 0.6), CFrame.new(-24, 11, 23.5), Color3.fromRGB(47, 107, 255), folder)
	signText(title, Enum.NormalId.Back, "TREADMILLS - get stronger!", nil, Color3.new(1, 1, 1))
	signText(title, Enum.NormalId.Front, "TREADMILLS", nil, Color3.new(1, 1, 1))
	for i, t in ipairs(Config.TREADMILLS) do
		local cf = CFrame.new(-37 + (i - 1) * 6.5, 0, 32)
		local model = BlockRig.buildStatic(ModelData.props.Treadmill, cf, folder, "Treadmill_" .. t.id, { accent = t.color, collide = true, studs = true })
		model:SetAttribute("Id", t.id)
		-- invisible box used to find who is running on it
		local zone = block("RunZone", Vector3.new(4.5, 6, 9.5), cf * CFrame.new(0, 3.9, 0.1), Color3.new(1, 1, 1), model)
		zone.Transparency = 1
		zone.CanCollide = false
		zone.CanQuery = false
		zone.CanTouch = false
		local sign = block("Sign", Vector3.new(6, 2.4, 0.4), cf * CFrame.new(0, 7.2, -5.2), Color3.fromRGB(27, 42, 74), model)
		signText(sign, Enum.NormalId.Back, t.name .. "  +" .. t.gain .. "/s", nil, t.color)
		signText(sign, Enum.NormalId.Front, t.name .. "  +" .. t.gain .. "/s", nil, t.color)
		if t.cost > 0 then
			local prompt = Instance.new("ProximityPrompt")
			prompt.Name = "BuyPrompt"
			prompt.ActionText = "Buy $" .. Config.format(t.cost)
			prompt.ObjectText = t.name .. " Treadmill"
			prompt.KeyboardKeyCode = Enum.KeyCode.R
			prompt.HoldDuration = 0
			prompt.MaxActivationDistance = 9
			prompt.RequiresLineOfSight = false
			prompt:SetAttribute("Tread", t.id)
			prompt.Parent = zone
			prompt.Triggered:Connect(function(player)
				buyTreadmill(player, t.id)
			end)
		end
		treadmills[t.id] = { cf = cf, def = t }
	end
end

-- a cute house next to the zoo pen (made in Blender: blender/house.py)
local function buildHouse(world)
	local cf = CFrame.new(58, 0, 26) * CFrame.Angles(0, math.pi / 2, 0)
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

-- a dirt cliff with a grass top and grass "drips" down its face.
-- side = +1: the cliff is on the +X side of x (its inner face looks at -X); -1 the opposite.
-- axis = "Z" runs along Z, "X" runs along X (then side is +1 for +Z)
local function cliffRow(parent, rng, along0, along1, inner, side, axis)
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
		brick("Cliff", sz(depth, h, len), at(depth / 2, h / 2 - 1), (rng:NextNumber() < 0.5) and DIRT or DIRT2, parent)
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
local function fence(parent, a, b, gap)
	gap = gap or 5
	local d = b - a
	local len = d.Magnitude
	local dir = d.Unit
	local n = math.max(1, math.floor(len / gap + 0.5))
	for i = 0, n do
		local p = a + dir * (len * i / n)
		brick("FencePost", Vector3.new(1.2, 4.4, 1.2), CFrame.lookAt(p + Vector3.new(0, 2.2, 0), p + Vector3.new(0, 2.2, 0) + dir), WOOD2, parent).CanCollide = true
	end
	for _, y in ipairs({ 1.6, 3.3 }) do
		local mid = a + d / 2 + Vector3.new(0, y, 0)
		brick("FenceRail", Vector3.new(0.6, 0.8, len), CFrame.lookAt(mid, mid + dir), WOOD, parent).CanCollide = true
	end
end

-- yellow chevrons on the ground showing where to go
local function arrows(parent, from, to)
	local d = to - from
	local dir = Vector3.new(d.X, 0, d.Z).Unit
	local n = math.floor(d.Magnitude / 3)
	for i = 0, n do
		local pos = from + dir * (i * 3) + Vector3.new(0, 0.12, 0)
		local cf = CFrame.lookAt(pos, pos + dir)
		for _, s in ipairs({ -1, 1 }) do
			local bar = block("Arrow", Vector3.new(0.7, 0.15, 1.9), cf * CFrame.new(s * 0.55, 0, 0) * CFrame.Angles(0, s * math.rad(45), 0), Color3.fromRGB(255, 214, 10), parent, Enum.Material.Neon)
			bar.CanCollide = false
			bar.CanQuery = false
			bar.CanTouch = false
		end
	end
end

-- a market stall with a striped awning
local function stall(parent, cf, colorA, colorB, title, promptName, actionText)
	local m = Instance.new("Model")
	m.Name = title .. "Stall"
	m.Parent = parent
	brick("Counter", Vector3.new(10, 3.4, 3.4), cf * CFrame.new(0, 1.7, 0), WOOD, m).CanCollide = true
	brick("CounterTop", Vector3.new(10.6, 0.6, 4), cf * CFrame.new(0, 3.7, 0), WOOD2, m)
	for _, x in ipairs({ -4.8, 4.8 }) do
		for _, z in ipairs({ -1.4, 1.4 }) do
			brick("Pole", Vector3.new(0.8, 9, 0.8), cf * CFrame.new(x, 4.5, z), WOOD2, m)
		end
	end
	for i = 0, 7 do
		local x = -5.25 + i * 1.5
		local stripe = brick("Awning", Vector3.new(1.5, 0.5, 6.2), cf * CFrame.new(x + 0.75, 9.6, -0.4) * CFrame.Angles(math.rad(-14), 0, 0), (i % 2 == 0) and colorA or colorB, m)
		brick("Valance", Vector3.new(1.5, 1.2, 0.4), cf * CFrame.new(x + 0.75, 9.3, -3.5), (i % 2 == 0) and colorA or colorB, m)
		stripe.CanCollide = false
	end
	local sign = brick("Sign", Vector3.new(9, 2.6, 0.6), cf * CFrame.new(0, 11.8, 1), Color3.fromRGB(40, 40, 52), m)
	signText(sign, Enum.NormalId.Front, title, nil, Color3.new(1, 1, 1))
	signText(sign, Enum.NormalId.Back, title, nil, Color3.new(1, 1, 1))
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = promptName
	prompt.ActionText = actionText
	prompt.ObjectText = title
	prompt.KeyboardKeyCode = Enum.KeyCode.R
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = 12
	prompt.RequiresLineOfSight = false
	prompt.Parent = m.Counter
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

local function buildWorld()
	local world = Instance.new("Folder")
	world.Name = "KickZooWorld"
	world.Parent = workspace
	local W = Config.FIELD_WIDTH
	local rng = Random.new(7)
	local TILE = 10

	-- start area: lime checkerboard of studded bricks
	for ix = 0, W / TILE - 1 do
		for iz = 0, 5 - 1 do
			local c = ((ix + iz) % 2 == 0) and LIME or LIME2
			brick("StartArea", Vector3.new(TILE, 1, TILE), CFrame.new(-W / 2 + TILE / 2 + ix * TILE, -0.5, TILE / 2 + iz * TILE), c, world)
		end
	end
	block("KickLine", Vector3.new(W, 0.05, 1), CFrame.new(0, 0.03, 0), Color3.new(1, 1, 1), world, Enum.Material.Neon)
	local spawn = Instance.new("SpawnLocation")
	spawn.Anchored = true
	spawn.Size = Vector3.new(12, 1, 12)
	spawn.CFrame = CFrame.new(0, 0.01, 24)
	spawn.Color = Color3.fromRGB(255, 107, 26)
	spawn.Material = Enum.Material.Plastic
	spawn.TopSurface = Enum.SurfaceType.Studs
	spawn.Duration = 0
	spawn.Neutral = true
	spawn.Parent = world

	-- zones: checkerboards in each zone's colours
	for _, z in ipairs(Config.ZONES) do
		local c1 = z.color
		local c2 = z.color:Lerp(Color3.new(0, 0, 0), 0.12)
		local len = z.to - z.from
		local row = 0
		for d = z.from, z.to - 1, TILE do
			local l = math.min(TILE, z.to - d)
			for ix = 0, W / TILE - 1 do
				brick("Ground", Vector3.new(TILE, 1, l), CFrame.new(-W / 2 + TILE / 2 + ix * TILE, -0.5, -(d + l / 2)), ((ix + row) % 2 == 0) and c1 or c2, world)
			end
			row = row + 1
		end
		for _, s in ipairs({ -1, 1 }) do
			brick("Side", Vector3.new(64, 1, len), CFrame.new(s * (W / 2 + 32), -0.6, -(z.from + len / 2)), c2:Lerp(Color3.new(0, 0, 0), 0.08), world)
		end
		if z.from > 0 then
			for _, s in ipairs({ -1, 1 }) do
				brick("Post", Vector3.new(1.5, 16, 1.5), CFrame.new(s * 22, 8, -z.from), Color3.new(1, 1, 1), world)
			end
			local board = brick("Banner", Vector3.new(45, 5, 0.8), CFrame.new(0, 15, -z.from), Color3.fromRGB(255, 107, 26), world)
			signText(board, Enum.NormalId.Back, z.name .. "  " .. z.from .. " m", nil, Color3.new(1, 1, 1))
			signText(board, Enum.NormalId.Front, z.name, nil, Color3.new(1, 1, 1))
		end
		-- wooden fences along the field
		for _, s in ipairs({ -1, 1 }) do
			fence(world, Vector3.new(s * (W / 2 + 1), 0, -z.from), Vector3.new(s * (W / 2 + 1), 0, -z.to), 8)
		end
	end
	for _, s in ipairs({ -1, 1 }) do
		brick("SideStart", Vector3.new(64, 1, 80), CFrame.new(s * (W / 2 + 32), -0.6, 40), LIME2, world)
	end
	brick("BackGround", Vector3.new(W, 1, 30), CFrame.new(0, -0.6, 65), LIME2, world)

	-- dirt-and-grass cliffs all around
	local cliffs = Instance.new("Folder")
	cliffs.Name = "Cliffs"
	cliffs.Parent = world
	local EDGE = W / 2 + 64
	cliffRow(cliffs, rng, -Config.MAX_DISTANCE - 20, 80, EDGE, 1, "Z")
	cliffRow(cliffs, rng, -Config.MAX_DISTANCE - 20, 80, -EDGE, -1, "Z")
	cliffRow(cliffs, rng, -EDGE - 14, EDGE + 14, 80, 1, "X")
	cliffRow(cliffs, rng, -EDGE - 14, EDGE + 14, -Config.MAX_DISTANCE - 20, -1, "X")

	-- distance markers every 50 m
	for d = 50, 800, 50 do
		block("Line", Vector3.new(W, 0.05, 0.5), CFrame.new(0, 0.03, -d), Color3.new(1, 1, 1), world).Transparency = 0.4
		local sign = brick("Marker", Vector3.new(5, 3, 0.6), CFrame.new(-W / 2 - 4, 2.5, -d), Color3.fromRGB(40, 40, 52), world)
		signText(sign, Enum.NormalId.Back, d .. " m", nil, Color3.new(1, 1, 1))
	end

	-- Blender props along the sides
	local props = Instance.new("Folder")
	props.Name = "Props"
	props.Parent = world
	for _, z in ipairs(Config.ZONES) do
		local d = z.from + 6
		while d < z.to do
			for _, s in ipairs({ -1, 1 }) do
				if rng:NextNumber() > 0.35 then
					local name = z.props[rng:NextInteger(1, #z.props)]
					local x = s * (W / 2 + 6 + rng:NextNumber() * 50)
					BlockRig.buildStatic(ModelData.props[name], CFrame.new(x, 0, -d) * CFrame.Angles(0, rng:NextNumber() * math.pi * 2, 0), props, name, { studs = true })
				end
			end
			d = d + 12 + rng:NextNumber() * 10
		end
	end
	for i = 1, 8 do
		local x = -(W / 2 + 8 + (i % 3) * 14)
		BlockRig.buildStatic(ModelData.props.Tree, CFrame.new(x, 0, 2 + i * 8), props, "Tree", { studs = true })
	end

	-- the start area: treadmills, the shop stall, the house, giants and arrows
	buildTreadmills(world)
	buildHouse(world)
	fence(world, Vector3.new(-40, 0, 40), Vector3.new(-8, 0, 40), 4)
	stall(world, CFrame.new(-2, 0, 50) * CFrame.Angles(0, math.pi, 0), Color3.fromRGB(47, 140, 255), Color3.new(1, 1, 1), "SHOP", "ShopPrompt", "Open shop")
	-- animals face -Z; turn them to look at the start area
	giant(world, "dragon", CFrame.new(-66, 0, 54) * CFrame.Angles(0, math.rad(-52), 0), 6, Color3.fromRGB(255, 120, 40))
	giant(world, "unicorn", CFrame.new(74, 0, 56) * CFrame.Angles(0, math.rad(54), 0), 6, Color3.fromRGB(190, 120, 255))
	local paths = Instance.new("Folder")
	paths.Name = "Arrows"
	paths.Parent = world
	arrows(paths, Vector3.new(-6, 0, 24), Vector3.new(-22, 0, 24))
	arrows(paths, Vector3.new(6, 0, 24), Vector3.new(16, 0, 24))
	arrows(paths, Vector3.new(0, 0, 17), Vector3.new(0, 0, 3))
	arrows(paths, Vector3.new(0, 0, 31), Vector3.new(0, 0, 44))

	-- bright, colourful light
	Lighting.ClockTime = 14.5
	Lighting.Brightness = 3
	Lighting.OutdoorAmbient = Color3.fromRGB(165, 165, 175)
	Lighting.EnvironmentDiffuseScale = 0.6
	Lighting.FogEnd = 1500
	Lighting.FogColor = Color3.fromRGB(170, 220, 255)
	local cc = Instance.new("ColorCorrectionEffect")
	cc.Saturation = 0.25
	cc.Contrast = 0.06
	cc.Parent = Lighting
	local bloom = Instance.new("BloomEffect")
	bloom.Intensity = 0.35
	bloom.Size = 18
	bloom.Threshold = 1.6
	bloom.Parent = Lighting
	local clouds = Instance.new("Clouds")
	clouds.Cover = 0.5
	clouds.Density = 0.55
	clouds.Parent = workspace.Terrain
end
buildWorld()

----------------------------------------------------------------------- data
local store = nil
pcall(function()
	store = DataStoreService:GetDataStore("KickZoo_v1")
end)

local profiles = {}

local function newProfile()
	return { money = 0, strength = 0, tlevel = 0, up = { slots = 0, luck = 0, meter = 0 }, zoo = {}, best = 0, treads = { basic = true }, pets = {} }
end

local function incomeOf(p)
	local total = 0
	for id, n in pairs(p.zoo) do
		local a = Config.ANIMAL_BY_ID[id]
		if a then
			total = total + a.income * n
		end
	end
	return total * Config.incomeMult(p.pets)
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
	player:SetAttribute("Strength", p.strength)
	player:SetAttribute("TreadLevel", p.tlevel or 0)
	for k, v in pairs(p.up) do
		player:SetAttribute("Up_" .. k, v)
	end
	player:SetAttribute("Zoo", HttpService:JSONEncode(p.zoo))
	player:SetAttribute("Pets", HttpService:JSONEncode(p.pets))
	player:SetAttribute("Treads", HttpService:JSONEncode(p.treads))
	player:SetAttribute("Best", p.best)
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
			if type(data.treads) == "table" then
				for id, v in pairs(data.treads) do
					if Config.TREADMILL_BY_ID[id] and v then
						p.treads[id] = true
					end
				end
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
			if type(data.pets) == "table" then
				for _, id in ipairs(data.pets) do
					if type(id) == "string" and #p.pets < Config.carrySlots(p.up.slots) and countIn(p.pets, id) < (p.zoo[id] or 0) then
						table.insert(p.pets, id)
					end
				end
			end
		end
		p.loaded = ok
	end
	profiles[player] = p
	publish(player)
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

-- treadmills: Strength for everyone running on one they own
local function onTreadmill(player)
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	if not root then
		return nil
	end
	for id, t in pairs(treadmills) do
		local lp = t.cf:PointToObjectSpace(root.Position)
		if math.abs(lp.X) < 2.9 and math.abs(lp.Z) < 5.4 and lp.Y > 0 and lp.Y < 7 then
			return id
		end
	end
	return nil
end

task.spawn(function()
	while true do
		task.wait(1)
		for player, p in pairs(profiles) do
			local id = onTreadmill(player)
			if id and p.treads[id] then
				local gain = Config.TREADMILL_BY_ID[id].gain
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

buyTreadmill = function(player, id)
	local p = profiles[player]
	local t = Config.TREADMILL_BY_ID[id]
	if not p or not t or p.treads[id] or p.money < t.cost then
		return false
	end
	p.money = p.money - t.cost
	p.treads[id] = true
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

KickFn.OnServerInvoke = function(player, power)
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
	local area = Config.KICK_AREA
	if pos.Z < area.minZ or pos.Z > area.maxZ or math.abs(pos.X) > area.halfX then
		return nil
	end
	lastKick[player] = now

	power = math.clamp(power, 0, 1)
	local dist, perfect = Config.kickDistance(power, p.strength, p.pets)
	local zone = Config.zoneAt(dist)
	local luck = Config.totalLuck(p.up.luck, p.pets)
	local animal = rollAnimal(zone, luck)
	local isNew = (p.zoo[animal.id] or 0) == 0
	local gained = Config.petEffects(p.pets).abilities.rainbow and 2 or 1
	p.zoo[animal.id] = (p.zoo[animal.id] or 0) + gained
	p.best = math.max(p.best, dist)

	local result = {
		dist = dist,
		perfect = perfect,
		animal = animal.id,
		isNew = isNew,
		count = p.zoo[animal.id],
		gained = gained,
		fromX = pos.X,
		fromZ = pos.Z,
		landX = math.clamp(pos.X + (math.random() - 0.5) * 10, -area.halfX, area.halfX),
		odds = math.max(1, math.floor(animal.odds / luck + 0.5)),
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
	if animal.odds >= 25 then
		AnnounceFx:FireAllClients(player.DisplayName, animal.id, result.odds, Config.flightTime(dist) + 0.5)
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

-- carry an animal from your zoo (it rides on your head and gives its power)
CarryFn.OnServerInvoke = function(player, id)
	local p = profiles[player]
	if not p or type(id) ~= "string" or not Config.ANIMAL_BY_ID[id] then
		return false
	end
	if #p.pets >= Config.carrySlots(p.up.slots) then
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
