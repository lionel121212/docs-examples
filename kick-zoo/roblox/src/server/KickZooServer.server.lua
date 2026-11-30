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
		local model = BlockRig.buildStatic(ModelData.props.Treadmill, cf, folder, "Treadmill_" .. t.id, { accent = t.color, collide = true })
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
	BlockRig.buildStatic(HouseData, cf, world, "House", { collide = true })
end

local function buildWorld()
	local world = Instance.new("Folder")
	world.Name = "KickZooWorld"
	world.Parent = workspace
	local W = Config.FIELD_WIDTH

	-- start area + kick line
	block("StartArea", Vector3.new(W, 1, 50), CFrame.new(0, -0.5, 25), Color3.fromRGB(110, 214, 90), world)
	block("KickLine", Vector3.new(W, 0.05, 1), CFrame.new(0, 0.03, 0), Color3.new(1, 1, 1), world, Enum.Material.Neon)
	local spawn = Instance.new("SpawnLocation")
	spawn.Anchored = true
	spawn.Size = Vector3.new(12, 1, 12)
	spawn.CFrame = CFrame.new(0, 0.01, 24)
	spawn.Color = Color3.fromRGB(255, 107, 26)
	spawn.Duration = 0
	spawn.Neutral = true
	spawn.Parent = world

	-- zones, striped like a football pitch
	for _, z in ipairs(Config.ZONES) do
		z.ground = z.ground or z.color
		z.ground2 = z.ground2 or z.color:Lerp(Color3.new(1, 1, 1), 0.12)
		local len = z.to - z.from
		local i = 0
		for d = z.from, z.to - 1, 10 do
			local l = math.min(10, z.to - d)
			block("Ground", Vector3.new(W, 1, l), CFrame.new(0, -0.5, -(d + l / 2)), (i % 2 == 0) and z.ground2 or z.ground, world)
			i = i + 1
		end
		for _, s in ipairs({ -1, 1 }) do
			block("Side", Vector3.new(120, 1, len), CFrame.new(s * (W / 2 + 60), -0.6, -(z.from + len / 2)), z.ground:Lerp(Color3.new(0, 0, 0), 0.2), world)
		end
		if z.from > 0 then
			for _, s in ipairs({ -1, 1 }) do
				block("Post", Vector3.new(1, 16, 1), CFrame.new(s * 22, 8, -z.from), Color3.new(1, 1, 1), world)
			end
			local board = block("Banner", Vector3.new(45, 5, 0.6), CFrame.new(0, 15, -z.from), Color3.fromRGB(255, 107, 26), world)
			signText(board, Enum.NormalId.Back, z.name .. "  " .. z.from .. " m", nil, Color3.new(1, 1, 1))
			signText(board, Enum.NormalId.Front, z.name, nil, Color3.new(1, 1, 1))
		end
	end
	block("SideStart", Vector3.new(120, 1, 50), CFrame.new(-(W / 2 + 60), -0.6, 25), Color3.fromRGB(76, 166, 59), world)
	block("SideStart", Vector3.new(120, 1, 50), CFrame.new(W / 2 + 60, -0.6, 25), Color3.fromRGB(76, 166, 59), world)

	-- distance markers every 50 m
	for d = 50, 800, 50 do
		block("Line", Vector3.new(W, 0.05, 0.5), CFrame.new(0, 0.03, -d), Color3.new(1, 1, 1), world).Transparency = 0.4
		local sign = block("Marker", Vector3.new(5, 3, 0.4), CFrame.new(-W / 2 - 3, 2.5, -d), Color3.fromRGB(27, 42, 74), world)
		signText(sign, Enum.NormalId.Back, d .. " m", nil, Color3.new(1, 1, 1))
	end

	-- Blender props along the sides
	local rng = Random.new(7)
	local props = Instance.new("Folder")
	props.Name = "Props"
	props.Parent = world
	for _, z in ipairs(Config.ZONES) do
		local d = z.from + 6
		while d < z.to do
			for _, s in ipairs({ -1, 1 }) do
				if rng:NextNumber() > 0.35 then
					local name = z.props[rng:NextInteger(1, #z.props)]
					local x = s * (W / 2 + 4 + rng:NextNumber() * 40)
					BlockRig.buildStatic(ModelData.props[name], CFrame.new(x, 0, -d) * CFrame.Angles(0, rng:NextNumber() * math.pi * 2, 0), props, name)
				end
			end
			d = d + 12 + rng:NextNumber() * 10
		end
	end
	for i = 1, 10 do
		local s = (i % 2 == 0) and 1 or -1
		local z = 6 + i * 4
		if not (s == 1 and math.abs(z - 26) < 13) then -- keep the house garden clear
			BlockRig.buildStatic(ModelData.props.Tree, CFrame.new(s * (W / 2 + 6 + (i % 3) * 10), 0, z), props, "Tree")
		end
	end

	buildTreadmills(world)
	buildHouse(world)

	Lighting.ClockTime = 14
	Lighting.Brightness = 2.5
	Lighting.OutdoorAmbient = Color3.fromRGB(150, 150, 160)
	Lighting.FogEnd = 1400
	Lighting.FogColor = Color3.fromRGB(170, 220, 255)
end
buildWorld()

----------------------------------------------------------------------- data
local store = nil
pcall(function()
	store = DataStoreService:GetDataStore("KickZoo_v1")
end)

local profiles = {}

local function newProfile()
	return { money = 0, strength = 0, up = { slots = 0, luck = 0, meter = 0 }, zoo = {}, best = 0, treads = { basic = true }, pets = {} }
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
		task.wait(0.5)
		for player, p in pairs(profiles) do
			local id = onTreadmill(player)
			if id and p.treads[id] then
				p.strength = p.strength + Config.TREADMILL_BY_ID[id].gain * 0.5
				player:SetAttribute("Strength", p.strength)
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
