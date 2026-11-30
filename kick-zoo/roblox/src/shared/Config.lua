-- Kick Zoo: shared game balance. Used by the server (economy) and the client (UI).
local Config = {}

Config.FIELD_WIDTH = 300         -- studs (wide enough for every base to kick into)
Config.KICK_LINE_Z = 0           -- distance is measured from here towards -Z
Config.KICK_AREA = { minZ = -6, maxZ = 70, halfX = 38 }
Config.KICK_COOLDOWN = 3.6       -- seconds between kicks (server-enforced)
Config.PERFECT_AT = 0.88         -- meter value that counts as a "PERFECT" kick
Config.MAX_DISTANCE = 815
Config.PET_SCALE = 0.55          -- pets that follow you are smaller than in the zoo
Config.FIELD_Y = -14             -- the field lies this far below the kick platform

-- player bases along the edge of the platform. Each one has a kick pad, a treadmill
-- and a zoo pen; every player who joins gets their own base.
Config.BASES = {
	{ x = -125, color = Color3.fromRGB(255, 80, 80) },
	{ x = -75,  color = Color3.fromRGB(255, 170, 40) },
	{ x = -25,  color = Color3.fromRGB(80, 200, 90) },
	{ x = 25,   color = Color3.fromRGB(60, 160, 255) },
	{ x = 75,   color = Color3.fromRGB(170, 90, 255) },
	{ x = 125,  color = Color3.fromRGB(255, 110, 200) },
}
Config.BASE_WIDTH = 50
-- positions inside a base (x across, z back from the cliff edge)
Config.BASE_PAD = Vector3.new(0, 0, 6)
Config.BASE_TREAD = Vector3.new(-14, 0, 28)
Config.BASE_PEN_MIN = Vector3.new(5, 0, 16)
Config.BASE_PEN_MAX = Vector3.new(21, 0, 42)
Config.BASE_SPAWN = Vector3.new(-4, 3, 46)
Config.BASE_Z = 10               -- bases start this far back from the cliff edge
Config.PLAZA_Z = 76              -- shops and the spawn are right behind the bases

function Config.basePos(i, offset)
	local b = Config.BASES[i] or Config.BASES[1]
	return Vector3.new(b.x, 0, Config.BASE_Z) + (offset or Vector3.new())
end

-- kick pads: one at the front of every base (they grow when you kick)
Config.PADS = {}
for i in ipairs(Config.BASES) do
	Config.PADS[i] = Config.basePos(i, Config.BASE_PAD)
end
Config.PAD_RADIUS = 4.5          -- stand this close to a pad's centre to kick

-- which kick you do depends on how much power you hit: a weak tap at the bottom
-- of the meter, a big spin kick near the top and a 360 flip kick when it is PERFECT
function Config.kickStyle(meter, perfect)
	if perfect then
		return "FlipKick"
	elseif meter >= 0.7 then
		return "PowerKick"
	elseif meter >= 0.35 then
		return "Kick"
	end
	return "WeakKick"
end

-- index of the kick pad at a world position, or nil
function Config.padAt(pos)
	for i, c in ipairs(Config.PADS) do
		local dx, dz = pos.X - c.X, pos.Z - c.Z
		if dx * dx + dz * dz <= Config.PAD_RADIUS * Config.PAD_RADIUS and pos.Y < 12 then
			return i
		end
	end
	return nil
end

-- balls you can buy in the BALLS shop: farther kicks and more luck
Config.BALLS = {
	{ id = "classic", name = "Classic Ball", cost = 0,        dist = 1.00, luck = 1.0, color = Color3.fromRGB(255, 255, 255), accent = Color3.fromRGB(30, 30, 30) },
	{ id = "beach",   name = "Beach Ball",   cost = 150,      dist = 1.10, luck = 1.0, color = Color3.fromRGB(255, 220, 60),  accent = Color3.fromRGB(255, 70, 90) },
	{ id = "melon",   name = "Melon Ball",   cost = 1500,     dist = 1.20, luck = 1.2, color = Color3.fromRGB(80, 190, 70),   accent = Color3.fromRGB(30, 110, 40) },
	{ id = "fire",    name = "Fire Ball",    cost = 20000,    dist = 1.35, luck = 1.3, color = Color3.fromRGB(255, 120, 30),  accent = Color3.fromRGB(255, 220, 60), neon = true },
	{ id = "ice",     name = "Ice Ball",     cost = 250000,   dist = 1.55, luck = 1.5, color = Color3.fromRGB(150, 230, 255), accent = Color3.fromRGB(255, 255, 255), neon = true },
	{ id = "galaxy",  name = "Galaxy Ball",  cost = 4000000,  dist = 1.80, luck = 2.0, color = Color3.fromRGB(130, 70, 230),  accent = Color3.fromRGB(255, 120, 230), neon = true },
}
Config.BALL_BY_ID = {}
for _, b in ipairs(Config.BALLS) do
	Config.BALL_BY_ID[b.id] = b
end

-- GIANT animals: the rarest catch. Any kick can turn into a giant one.
Config.GIANT_CHANCE = 1 / 1000   -- base chance per kick (luck makes it higher)
Config.GIANT_SCALE = 2.6         -- size of the giant that walks next to you
Config.GIANT_INCOME = 25         -- a giant earns this many times more money

function Config.giantChance(luck)
	return math.min(0.5, Config.GIANT_CHANCE * luck)
end

-- Roblox user ids that may open the admin panel (Studio play tests always can)
Config.ADMINS = { [3168878213] = true }

Config.ZONES = {
	{ id = "meadow", name = "Meadow", from = 0,   to = 80,  material = "Grass",       color = Color3.fromRGB(104, 228, 48),  props = { "Tree", "Bush" } },
	{ id = "desert", name = "Desert", from = 80,  to = 200, material = "Sand",        color = Color3.fromRGB(240, 207, 120), props = { "Cactus", "Skull" } },
	{ id = "snow",   name = "Snow",   from = 200, to = 360, material = "Snow",        color = Color3.fromRGB(240, 248, 255), props = { "Pine", "SnowRock" } },
	{ id = "lava",   name = "Lava",   from = 360, to = 560, material = "CrackedLava", color = Color3.fromRGB(110, 40, 30),   props = { "LavaRock" } },
	{ id = "cosmic", name = "Cosmic", from = 560, to = 820, material = "Salt",        color = Color3.fromRGB(120, 80, 220),  props = { "Crystal" } },
}

-- odds   = "1 in N" inside its zone
-- income = money per second for each one you own
-- power  = extra kick power while it follows you (+0.3 = +30%)
-- ability = special power only this animal has (while it follows you)
Config.ANIMALS = {
	{ id = "chick",      name = "Chick",      zone = "meadow", odds = 2,   income = 1,     power = 0.10 },
	{ id = "bunny",      name = "Bunny",      zone = "meadow", odds = 3,   income = 2,     power = 0.15, ability = "hop" },
	{ id = "piglet",     name = "Piglet",     zone = "meadow", odds = 8,   income = 6,     power = 0.30, ability = "piggybank" },
	{ id = "turtle",     name = "Turtle",     zone = "desert", odds = 3,   income = 15,    power = 0.50, ability = "calm" },
	{ id = "fox",        name = "Fox",        zone = "desert", odds = 12,  income = 45,    power = 1.00, ability = "lucky" },
	{ id = "penguin",    name = "Penguin",    zone = "snow",   odds = 4,   income = 120,   power = 1.50, ability = "aim" },
	{ id = "polar_bear", name = "Polar Bear", zone = "snow",   odds = 25,  income = 500,   power = 3.00, ability = "iceslide" },
	{ id = "lion",       name = "Lion",       zone = "lava",   odds = 6,   income = 1500,  power = 5.00, ability = "king" },
	{ id = "dragon",     name = "Dragon",     zone = "lava",   odds = 60,  income = 12000, power = 12.0, ability = "fire" },
	{ id = "unicorn",    name = "Unicorn",    zone = "cosmic", odds = 150, income = 80000, power = 30.0, ability = "rainbow" },
}

Config.ABILITIES = {
	hop       = { name = "Bunny Hop",    desc = "You run 50% faster" },
	piggybank = { name = "Piggy Bank",   desc = "+20% money from your zoo" },
	calm      = { name = "Slow and Steady", desc = "Power meter moves 30% slower" },
	lucky     = { name = "Lucky Tail",   desc = "Rare animals x1.5 more likely" },
	aim       = { name = "Perfect Aim",  desc = "Bigger PERFECT zone on the meter" },
	iceslide  = { name = "Ice Slide",    desc = "The ball slides 15% farther" },
	king      = { name = "King's Roar",  desc = "+50% money from your zoo" },
	fire      = { name = "Fire Kick",    desc = "Flaming ball flies 25% farther" },
	rainbow   = { name = "Rainbow Magic", desc = "Every animal you catch counts twice" },
}

Config.ANIMAL_BY_ID = {}
for _, a in ipairs(Config.ANIMALS) do
	Config.ANIMAL_BY_ID[a.id] = a
end

-- Treadmills: run on them to get Strength. Better ones cost money.
Config.TREADMILLS = {
	{ id = "basic",   name = "Basic",   gain = 1,   cost = 0,       color = Color3.fromRGB(80, 170, 255) },
	{ id = "silver",  name = "Silver",  gain = 5,   cost = 250,     color = Color3.fromRGB(200, 210, 225) },
	{ id = "gold",    name = "Gold",    gain = 25,  cost = 6000,    color = Color3.fromRGB(255, 200, 40) },
	{ id = "diamond", name = "Diamond", gain = 120, cost = 150000,  color = Color3.fromRGB(90, 240, 255) },
	{ id = "rainbow", name = "Rainbow", gain = 600, cost = 3000000, color = Color3.fromRGB(255, 90, 200) },
}
Config.TREADMILL_BY_ID = {}
for _, t in ipairs(Config.TREADMILLS) do
	Config.TREADMILL_BY_ID[t.id] = t
end

function Config.luckMult(level)
	return 1 + 0.3 * level
end

function Config.meterSpeed(level)
	return 1.25 * 0.88 ^ level
end

Config.UPGRADES = {
	{
		id = "slots", name = "Pet Slots", max = 3,
		cost = function(l) return ({ 2000, 50000, 1000000 })[l + 1] or 0 end,
		desc = function(l) return string.format("Take %d animals with you", 3 + l) end,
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

-- What the animals that follow you add up to.
-- pets: list of animal ids. Returns { mult = power multiplier, abilities = set }
function Config.petEffects(pets)
	local mult, abilities = 1, {}
	for _, id in ipairs(pets or {}) do
		local a = Config.ANIMAL_BY_ID[id]
		if a then
			mult = mult + a.power
			if a.ability then
				abilities[a.ability] = true
			end
		end
	end
	return { mult = mult, abilities = abilities }
end

function Config.kickPower(strength, pets)
	return (10 + strength) * Config.petEffects(pets).mult
end

function Config.maxDistance(power)
	return math.min(800, 38 * (math.max(power, 10) / 10) ^ 0.42)
end

function Config.perfectAt(abilities)
	return abilities.aim and 0.78 or Config.PERFECT_AT
end

-- distance for a meter value (0..1), strength and the pets that follow you
function Config.kickDistance(meter, strength, pets)
	local fx = Config.petEffects(pets)
	local perfect = meter >= Config.perfectAt(fx.abilities)
	local d = Config.maxDistance((10 + strength) * fx.mult) * (0.15 + 0.85 * meter ^ 1.3)
	if perfect then d = d * 1.15 end
	if fx.abilities.fire then d = d * 1.25 end
	if fx.abilities.iceslide then d = d * 1.15 end
	return math.clamp(d, 6, Config.MAX_DISTANCE), perfect
end

function Config.incomeMult(pets)
	local ab = Config.petEffects(pets).abilities
	local m = 1
	if ab.piggybank then m = m * 1.2 end
	if ab.king then m = m * 1.5 end
	return m
end

-- how many animals you can carry
function Config.carrySlots(slotsLevel)
	return 3 + (slotsLevel or 0)
end

-- luck with the Lucky Tail ability
function Config.totalLuck(luckLevel, pets)
	local m = Config.luckMult(luckLevel)
	if Config.petEffects(pets).abilities.lucky then m = m * 1.5 end
	return m
end

-- meter speed with Slow and Steady
function Config.totalMeterSpeed(meterLevel, pets)
	local s = Config.meterSpeed(meterLevel)
	if Config.petEffects(pets).abilities.calm then s = s * 0.7 end
	return s
end

Config.WALK_SPEED = 16
function Config.walkSpeed(pets)
	return Config.WALK_SPEED * (Config.petEffects(pets).abilities.hop and 1.5 or 1)
end

function Config.zoneAt(dist)
	for _, z in ipairs(Config.ZONES) do
		if dist >= z.from and dist < z.to then
			return z
		end
	end
	return Config.ZONES[#Config.ZONES]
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
