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
		BlockRig.buildStatic(ModelData.props.Tree, CFrame.new(s * (W / 2 + 6 + (i % 3) * 10), 0, 6 + i * 4), props, "Tree")
	end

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
	return { money = 0, up = { leg = 0, luck = 0, meter = 0 }, zoo = {}, best = 0 }
end

local function incomeOf(p)
	local total = 0
	for id, n in pairs(p.zoo) do
		local a = Config.ANIMAL_BY_ID[id]
		if a then
			total = total + a.income * n
		end
	end
	return total
end

local function publish(player)
	local p = profiles[player]
	if not p then
		return
	end
	player:SetAttribute("Money", p.money)
	player:SetAttribute("Income", incomeOf(p))
	player:SetAttribute("Up_leg", p.up.leg)
	player:SetAttribute("Up_luck", p.up.luck)
	player:SetAttribute("Up_meter", p.up.meter)
	player:SetAttribute("Zoo", HttpService:JSONEncode(p.zoo))
	player:SetAttribute("Best", p.best)
	local ls = player:FindFirstChild("leaderstats")
	if ls then
		ls.Money.Value = math.floor(p.money)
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
	local dist, perfect = Config.kickDistance(power, p.up.leg)
	local zone = Config.zoneAt(dist)
	local animal = rollAnimal(zone, Config.luckMult(p.up.luck))
	local isNew = (p.zoo[animal.id] or 0) == 0
	p.zoo[animal.id] = (p.zoo[animal.id] or 0) + 1
	p.best = math.max(p.best, dist)

	local result = {
		dist = dist,
		perfect = perfect,
		animal = animal.id,
		isNew = isNew,
		count = p.zoo[animal.id],
		fromX = pos.X,
		fromZ = pos.Z,
		landX = math.clamp(pos.X + (math.random() - 0.5) * 10, -area.halfX, area.halfX),
		odds = math.max(1, math.floor(animal.odds / Config.luckMult(p.up.luck) + 0.5)),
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
