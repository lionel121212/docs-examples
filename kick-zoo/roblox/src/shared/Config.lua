-- Kick Zoo: shared game balance. Used by the server (economy) and the client (UI).
local Config = {}

Config.FIELD_WIDTH = 80          -- studs
Config.KICK_LINE_Z = 0           -- distance is measured from here towards -Z
Config.KICK_AREA = { minZ = -6, maxZ = 46, halfX = 38 }
Config.KICK_COOLDOWN = 3.6       -- seconds between kicks (server-enforced)
Config.PERFECT_AT = 0.88         -- meter value that counts as a "PERFECT" kick
Config.MAX_DISTANCE = 815

Config.ZONES = {
	{ id = "meadow", name = "Meadow", from = 0,   to = 80,  ground = Color3.fromRGB(95, 207, 74),  ground2 = Color3.fromRGB(82, 189, 63),  props = { "Tree", "Bush" } },
	{ id = "desert", name = "Desert", from = 80,  to = 200, ground = Color3.fromRGB(240, 207, 114), ground2 = Color3.fromRGB(228, 192, 99), props = { "Cactus", "Skull" } },
	{ id = "snow",   name = "Snow",   from = 200, to = 360, ground = Color3.fromRGB(238, 246, 255), ground2 = Color3.fromRGB(219, 233, 247), props = { "Pine", "SnowRock" } },
	{ id = "lava",   name = "Lava",   from = 360, to = 560, ground = Color3.fromRGB(74, 29, 29),   ground2 = Color3.fromRGB(92, 34, 34),   props = { "LavaRock" } },
	{ id = "cosmic", name = "Cosmic", from = 560, to = 820, ground = Color3.fromRGB(106, 63, 200), ground2 = Color3.fromRGB(90, 50, 176),  props = { "Crystal" } },
}

-- odds = "1 in N" inside its zone, income = money per second for each one you own
Config.ANIMALS = {
	{ id = "chick",      name = "Chick",      zone = "meadow", odds = 2,   income = 1 },
	{ id = "bunny",      name = "Bunny",      zone = "meadow", odds = 3,   income = 2 },
	{ id = "piglet",     name = "Piglet",     zone = "meadow", odds = 8,   income = 6 },
	{ id = "turtle",     name = "Turtle",     zone = "desert", odds = 3,   income = 15 },
	{ id = "fox",        name = "Fox",        zone = "desert", odds = 12,  income = 45 },
	{ id = "penguin",    name = "Penguin",    zone = "snow",   odds = 4,   income = 120 },
	{ id = "polar_bear", name = "Polar Bear", zone = "snow",   odds = 25,  income = 500 },
	{ id = "lion",       name = "Lion",       zone = "lava",   odds = 6,   income = 1500 },
	{ id = "dragon",     name = "Dragon",     zone = "lava",   odds = 60,  income = 12000 },
	{ id = "unicorn",    name = "Unicorn",    zone = "cosmic", odds = 150, income = 80000 },
}

Config.ANIMAL_BY_ID = {}
for _, a in ipairs(Config.ANIMALS) do
	Config.ANIMAL_BY_ID[a.id] = a
end

function Config.maxDistance(level)
	return math.min(800, 38 * 1.17 ^ level)
end

function Config.luckMult(level)
	return 1 + 0.3 * level
end

function Config.meterSpeed(level)
	return 1.25 * 0.88 ^ level
end

Config.UPGRADES = {
	{
		id = "leg", name = "Kick Power", max = 40,
		cost = function(l) return math.floor(12 * 1.55 ^ l + 0.5) end,
		desc = function(l) return string.format("Max range: %d m", math.floor(Config.maxDistance(l))) end,
	},
	{
		id = "luck", name = "Luck", max = 20,
		cost = function(l) return math.floor(60 * 2.1 ^ l + 0.5) end,
		desc = function(l) return string.format("Rare animal chance x%.2f", Config.luckMult(l)) end,
	},
	{
		id = "meter", name = "Control", max = 6,
		cost = function(l) return math.floor(40 * 2.4 ^ l + 0.5) end,
		desc = function(l) return string.format("Power meter %d%% slower", math.floor(100 - Config.meterSpeed(l) / Config.meterSpeed(0) * 100 + 0.5)) end,
	},
}

Config.UPGRADE_BY_ID = {}
for _, u in ipairs(Config.UPGRADES) do
	Config.UPGRADE_BY_ID[u.id] = u
end

function Config.zoneAt(dist)
	for _, z in ipairs(Config.ZONES) do
		if dist >= z.from and dist < z.to then
			return z
		end
	end
	return Config.ZONES[#Config.ZONES]
end

-- distance for a given meter value (0..1)
function Config.kickDistance(power, legLevel)
	local perfect = power >= Config.PERFECT_AT
	local d = Config.maxDistance(legLevel) * (0.15 + 0.85 * power ^ 1.3)
	if perfect then
		d = d * 1.15
	end
	return math.clamp(d, 6, Config.MAX_DISTANCE), perfect
end

function Config.flightTime(dist)
	return 1.1 + math.sqrt(dist) * 0.16
end

function Config.format(n)
	if n < 1000 then
		return tostring(math.floor(n))
	end
	local units = { "K", "M", "B", "T", "Qa", "Qi" }
	local i = 0
	while n >= 1000 and i < #units do
		n = n / 1000
		i = i + 1
	end
	if n < 10 then
		return string.format("%.2f%s", n, units[i])
	elseif n < 100 then
		return string.format("%.1f%s", n, units[i])
	end
	return string.format("%d%s", math.floor(n), units[i])
end

return Config
