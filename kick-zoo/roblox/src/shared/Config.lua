-- Kick Zoo: shared game balance. Used by the server (economy) and the client (UI).
local Config = {}

Config.FIELD_WIDTH = 400         -- studs (wide enough for every base to kick into)
Config.KICK_LINE_Z = 0           -- distance is measured from here towards -Z
Config.KICK_AREA = { minZ = -6, maxZ = 70, halfX = 38 }
Config.KICK_COOLDOWN = 3.6       -- seconds between kicks (server-enforced)
Config.PERFECT_AT = 0.88         -- meter value that counts as a "PERFECT" kick
Config.MAX_DISTANCE = 4400
Config.PET_SCALE = 0.55          -- pets that follow you are smaller than in the zoo
Config.FIELD_Y = -14             -- the field lies this far below the kick platform

-- player bases along the edge of the platform. Each one has a kick pad, a treadmill
-- and a zoo pen; every player who joins gets their own base.
Config.BASES = {
	{ x = -250, color = Color3.fromRGB(255, 80, 80) },
	{ x = -150, color = Color3.fromRGB(255, 170, 40) },
	{ x = -50, color = Color3.fromRGB(80, 200, 90) },
	{ x = 50, color = Color3.fromRGB(60, 160, 255) },
	{ x = 150, color = Color3.fromRGB(170, 90, 255) },
	{ x = 250, color = Color3.fromRGB(255, 110, 200) },
}
Config.BASE_WIDTH = 72            -- bases are 100 studs apart: a wide garden between them
Config.BASE_DEPTH = 70
-- positions inside a base (x across, z back from the base's front edge)
Config.BASE_PAD = Vector3.new(0, 0, 6)
Config.BASE_TREAD = Vector3.new(-20, 0, 36)
Config.BASE_PEN_MIN = Vector3.new(5, 0, 14)   -- big pen: room for giants too
Config.BASE_PEN_MAX = Vector3.new(30, 0, 60)
Config.PEN_GIANT_SCALE = 1.7      -- giants in the pen are a bit smaller than the one that follows you
Config.BASE_SPAWN = Vector3.new(-12, 3, 58)
Config.BASE_Z = 34               -- bases start this far back from the cliff edge (room to walk to the kick zone)
Config.ROAD_Z = Config.BASE_Z + Config.BASE_DEPTH + 10   -- the road behind the bases
Config.PLAZA_Z = 154             -- shops and the spawn are behind the road

function Config.basePos(i, offset)
	local b = Config.BASES[i] or Config.BASES[1]
	return Vector3.new(b.x, 0, Config.BASE_Z) + (offset or Vector3.new())
end

-- index of the base whose ground is at a world position, or nil.
-- Players claim a free base by walking into it.
function Config.baseAt(pos)
	local hw = Config.BASE_WIDTH / 2
	for i, b in ipairs(Config.BASES) do
		if math.abs(pos.X - b.x) <= hw and pos.Z >= Config.BASE_Z and pos.Z <= Config.BASE_Z + Config.BASE_DEPTH then
			return i
		end
	end
	return nil
end

-- kick pads: everybody kicks from one shared KICK ZONE in the middle of the cliff edge
-- (pad i keeps the colour of base i). The rest of the edge is walled off.
Config.KICK_ZONE = { halfX = 31, minZ = 0, maxZ = 9.5 }
Config.PADS = {}
for i in ipairs(Config.BASES) do
	Config.PADS[i] = Vector3.new(-25 + (i - 1) * 10, 0, 5)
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
	{ id = "storm",   name = "Storm Ball",   cost = 300000000,      dist = 2.10, luck = 2.6, color = Color3.fromRGB(90, 120, 255), accent = Color3.fromRGB(255, 255, 120), neon = true },
	{ id = "sun",     name = "Sun Ball",     cost = 40000000000,    dist = 2.50, luck = 3.4, color = Color3.fromRGB(255, 200, 40), accent = Color3.fromRGB(255, 90, 20), neon = true },
	{ id = "void",    name = "Void Ball",    cost = 5000000000000,  dist = 3.00, luck = 4.5, color = Color3.fromRGB(30, 10, 50),  accent = Color3.fromRGB(180, 80, 255), neon = true },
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

-- a river runs between two worlds (ZONE_GAP studs wide); a ball that lands in
-- it counts for the world before it
Config.ZONE_GAP = 40
Config.ZONES = {
	{ id = "meadow", name = "Meadow", from = 0, to = 120,  material = "Grass",       color = Color3.fromRGB(104, 228, 48),  props = { "Tree", "Bush" } },
	{ id = "desert", name = "Desert", from = 160, to = 340, material = "Sand",        color = Color3.fromRGB(240, 207, 120), props = { "Cactus", "Skull" } },
	{ id = "snow",   name = "Snow",   from = 380, to = 600, material = "Snow",        color = Color3.fromRGB(240, 248, 255), props = { "Pine", "SnowRock" } },
	{ id = "lava",   name = "Lava",   from = 640, to = 920, material = "CrackedLava", color = Color3.fromRGB(110, 40, 30),   props = { "LavaRock" } },
	{ id = "cosmic", name = "Cosmic", from = 960, to = 1300, material = "Salt",        color = Color3.fromRGB(120, 80, 220),  props = { "Crystal" } },
	{ id = "crystal", name = "Crystal Caves", from = 1340, to = 1760, material = "Glacier", color = Color3.fromRGB(70, 200, 210),  props = { "Crystal", "SnowRock" } },
	{ id = "thunder", name = "Thunder Peaks", from = 1800, to = 2300, material = "Slate",   color = Color3.fromRGB(90, 100, 130),  props = { "Pine", "SnowRock" } },
	{ id = "ocean",   name = "Coral Ocean",   from = 2340, to = 2900, material = "Sand",    color = Color3.fromRGB(255, 225, 160), props = { "Bush", "SnowRock" } },
	{ id = "sun",     name = "Sun Temple",    from = 2940, to = 3600, material = "Sand",    color = Color3.fromRGB(255, 190, 70),  props = { "Cactus", "Skull" } },
	{ id = "void",    name = "Neon Void",     from = 3640, to = 4420, material = "Slate",   color = Color3.fromRGB(35, 25, 60),    props = { "Crystal", "LavaRock" } },
}

-- odds   = "1 in N" inside its zone
-- income = money per second for each one you own
-- power  = extra kick power while it follows you (+0.3 = +30%)
-- ability = special power only this animal has (while it follows you)
Config.ANIMALS = {
	{ id = "chick",      name = "Chick",      zone = "meadow", odds = 2,   income = 1,     power = 0.10 },
	{ id = "bunny",      name = "Bunny",      zone = "meadow", odds = 3,   income = 2,     power = 0.15, ability = "hop" },
	{ id = "puppy",      name = "Puppy",      zone = "meadow", odds = 5,   income = 4,     power = 0.20, ability = "hop" },
	{ id = "piglet",     name = "Piglet",     zone = "meadow", odds = 8,   income = 6,     power = 0.30, ability = "piggybank" },
	{ id = "turtle",     name = "Turtle",     zone = "desert", odds = 3,   income = 15,    power = 0.50, ability = "calm" },
	{ id = "fox",        name = "Fox",        zone = "desert", odds = 12,  income = 45,    power = 1.00, ability = "lucky" },
	{ id = "camel",      name = "Camel",      zone = "desert", odds = 20,  income = 80,    power = 1.20, ability = "calm" },
	{ id = "penguin",    name = "Penguin",    zone = "snow",   odds = 4,   income = 120,   power = 1.50, ability = "aim" },
	{ id = "polar_bear", name = "Polar Bear", zone = "snow",   odds = 25,  income = 500,   power = 3.00, ability = "iceslide" },
	{ id = "lion",       name = "Lion",       zone = "lava",   odds = 6,   income = 1500,  power = 5.00, ability = "king" },
	{ id = "dragon",     name = "Dragon",     zone = "lava",   odds = 60,  income = 12000, power = 12.0, ability = "fire" },
	{ id = "lava_rhino", name = "Lava Rhino", zone = "lava",   odds = 25,  income = 5000,  power = 8.00, ability = "fire", cine = "volcano" },
	{ id = "astro_owl",  name = "Astro Owl",  zone = "cosmic", odds = 30,  income = 30000, power = 20.0, ability = "aim" },
	{ id = "unicorn",    name = "Unicorn",    zone = "cosmic", odds = 150, income = 80000, power = 30.0, ability = "rainbow" },
	-- far away worlds: much cooler (and much richer) creatures
	{ id = "crystal_wolf", name = "Crystal Wolf", zone = "crystal", odds = 5,   income = 250000,       power = 45,   ability = "shard" },
	{ id = "crystal_deer", name = "Crystal Deer", zone = "crystal", odds = 12,  income = 600000,       power = 55,   ability = "shard" },
	{ id = "golem",        name = "Gem Golem",    zone = "crystal", odds = 30,  income = 1200000,      power = 70,   ability = "stone" },
	{ id = "griffin",      name = "Griffin",      zone = "thunder", odds = 6,   income = 4000000,      power = 100,  ability = "glide" },
	{ id = "thunderbird",  name = "Thunderbird",  zone = "thunder", odds = 40,  income = 20000000,     power = 160,  ability = "storm" },
	{ id = "shark",        name = "Shark",        zone = "ocean",   odds = 6,   income = 60000000,     power = 220,  ability = "chomp" },
	{ id = "kraken",       name = "Kraken",       zone = "ocean",   odds = 50,  income = 300000000,    power = 350,  ability = "tentacle" },
	{ id = "sun_tiger",    name = "Sun Tiger",    zone = "sun",     odds = 8,   income = 1000000000,   power = 500,  ability = "sunpounce" },
	{ id = "sun_beetle",   name = "Sun Beetle",   zone = "sun",     odds = 25,  income = 3000000000,   power = 650,  ability = "sunpounce" },
	{ id = "phoenix",      name = "Phoenix",      zone = "sun",     odds = 70,  income = 6000000000,   power = 800,  ability = "rebirth" },
	{ id = "void_cat",     name = "Void Cat",     zone = "void",    odds = 10,  income = 20000000000,  power = 1200, ability = "phase" },
	{ id = "robo_dog",     name = "Robo Dog",     zone = "void",    odds = 40,  income = 60000000000,  power = 1500, ability = "rocket", cine = "assemble" },
	{ id = "mecha_rex",    name = "Mecha Rex",    zone = "void",    odds = 150, income = 150000000000, power = 2000, ability = "rocket" },
	-- dragons of the far worlds (recolored dragon models, see EggPets.lua)
	{ id = "frost_dragon", name = "Frost Dragon", zone = "snow",    odds = 80,  income = 3000,          power = 6,    ability = "iceslide", base = "dragon", palette = { { 50, 110, 200 }, { 225, 245, 255 } }, cine = "volcano" },
	{ id = "storm_dragon", name = "Storm Dragon", zone = "thunder", odds = 90,  income = 60000000,      power = 220,  ability = "storm",    base = "dragon", palette = { { 25, 25, 80 },   { 120, 220, 255 } }, cine = "storm" },
	{ id = "sea_dragon",   name = "Sea Dragon",   zone = "ocean",   odds = 100, income = 900000000,     power = 450,  ability = "chomp",    base = "dragon", palette = { { 10, 60, 90 },   { 70, 235, 200 } },  cine = "abyss" },
	{ id = "void_dragon",  name = "Void Dragon",  zone = "void",    odds = 300, income = 400000000000,  power = 2600, ability = "phase",    base = "dragon", palette = { { 12, 6, 24 },    { 175, 60, 255 } },  cine = "portal" },
	-- Mystery Egg animals (Robux only, never from a kick). boost: stronger than your best animal by this much.
	-- base/palette: a recolored copy of another animal's model (see EggPets.lua)
	{ id = "shadow_wolf",    name = "Shadow Wolf",    zone = "egg", odds = 2,  chance = 50, boost = 0.2, income = 100,  power = 1,  ability = "shadow",    base = "crystal_wolf", palette = { { 18, 8, 32 },   { 150, 70, 235 } } },
	{ id = "golden_lion",    name = "Golden Lion",    zone = "egg", odds = 3,  chance = 30, boost = 0.4, income = 300,  power = 2,  ability = "midas",     base = "lion",         palette = { { 130, 80, 0 },  { 255, 230, 100 } } },
	{ id = "galaxy_unicorn", name = "Galaxy Unicorn", zone = "egg", odds = 7,  chance = 15, boost = 0.8, income = 1000, power = 5,  ability = "starluck",  base = "unicorn",      palette = { { 40, 20, 140 }, { 255, 110, 220 } } },
	{ id = "celestial_dragon", name = "Celestial Dragon", zone = "egg", odds = 20, chance = 5, boost = 1.0, income = 3000, power = 10, ability = "celestial", base = "dragon", palette = { { 235, 160, 30 }, { 255, 250, 210 } }, eggGiant = true },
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
	shard     = { name = "Crystal Shards", desc = "Rare animals x2 more likely" },
	stone     = { name = "Rock Solid",   desc = "+100% money from your zoo" },
	glide     = { name = "Sky Glide",    desc = "The ball glides 20% farther" },
	storm     = { name = "Lightning Kick", desc = "Every kick is a bit stronger (+30%)" },
	chomp     = { name = "Feeding Frenzy", desc = "+150% money from your zoo" },
	tentacle  = { name = "Ink Cloud",    desc = "Power meter 40% slower" },
	sunpounce = { name = "Sun Pounce",   desc = "The ball flies 30% farther" },
	rebirth   = { name = "Rebirth Flame", desc = "Giant animals x3 more likely" },
	phase     = { name = "Phase Shift",  desc = "Rare animals x3 more likely" },
	rocket    = { name = "Rocket Boost", desc = "The ball flies 50% farther" },
	-- Robux only (Mystery Egg)
	shadow    = { name = "Shadow Step",  desc = "ROBUX ONLY: ball flies 40% farther", robux = true },
	midas     = { name = "Midas Touch",  desc = "ROBUX ONLY: x3 money from your zoo", robux = true },
	starluck  = { name = "Star Luck",    desc = "ROBUX ONLY: rare animals x4 more likely", robux = true },
	celestial = { name = "Celestial Power", desc = "ROBUX ONLY: x2 distance, x5 money, x5 luck", robux = true },
}

-- the Mystery Egg (bought with Robux): the animals inside and how many eggs you can buy at once
Config.EGG_PETS = {}
for _, a in ipairs(Config.ANIMALS) do
	if a.zone == "egg" then
		table.insert(Config.EGG_PETS, a)
	end
end

-- pick an egg animal by its chance (r = 0..1)
function Config.rollEgg(r)
	local total = 0
	for _, a in ipairs(Config.EGG_PETS) do
		total = total + a.chance
	end
	local x = r * total
	for _, a in ipairs(Config.EGG_PETS) do
		x = x - a.chance
		if x < 0 then
			return a
		end
	end
	return Config.EGG_PETS[#Config.EGG_PETS]
end

-- your best animal (by power and by money) that did not come from an egg: egg animals are stronger than it
function Config.eggRef(zoo, giants)
	local power, income = 0, 0
	for _, list in ipairs({ zoo or {}, giants or {} }) do
		for id, n in pairs(list) do
			local a = Config.ANIMAL_BY_ID and Config.ANIMAL_BY_ID[id]
			if a and a.zone ~= "egg" and (tonumber(n) or 0) > 0 then
				power = math.max(power, a.power)
				income = math.max(income, a.income)
			end
		end
	end
	return { power = power, income = income }
end

-- an animal's power and money for you (egg animals grow with your best animal)
function Config.statsFor(a, ref)
	if a.boost and ref then
		return math.max(a.power, ref.power * (1 + a.boost)), math.max(a.income, ref.income * (1 + a.boost))
	end
	return a.power, a.income
end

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
	{ id = "crystal", name = "Crystal", gain = 4000,  cost = 200000000,    color = Color3.fromRGB(70, 230, 230) },
	{ id = "solar",   name = "Solar",   gain = 30000, cost = 20000000000,  color = Color3.fromRGB(255, 170, 40) },
	{ id = "void",    name = "Void",    gain = 250000, cost = 2000000000000, color = Color3.fromRGB(140, 60, 255) },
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

-- Robux store (the SHOP button). Make each item on the Creator Dashboard
-- (Monetization > Developer Products, or Passes for kind = "pass") and paste its id here.
-- While an id is 0 the item is free, and only in Studio, so it can be tested.
Config.BOOST_SECS = 15 * 60
Config.STORE = {
	{ id = "megg1",  kind = "product", productId = 0, robux = 99,   section = "Mystery Egg", hatch = 1,  icon = "🥚", name = "1 Egg",   desc = "", color = Color3.fromRGB(150, 80, 255) },
	{ id = "megg3",  kind = "product", productId = 0, robux = 279,  section = "Mystery Egg", hatch = 3,  icon = "🥚", name = "3 Eggs",  desc = "", color = Color3.fromRGB(150, 80, 255) },
	{ id = "megg8",  kind = "product", productId = 0, robux = 699,  section = "Mystery Egg", hatch = 8,  icon = "🥚", name = "8 Eggs",  desc = "", color = Color3.fromRGB(150, 80, 255) },
	{ id = "megg16", kind = "product", productId = 0, robux = 1299, section = "Mystery Egg", hatch = 16, icon = "🥚", name = "16 Eggs", desc = "", color = Color3.fromRGB(150, 80, 255) },
	{ id = "luck2",      kind = "product", productId = 0, robux = 29,  section = "Potions", icon = "🍀", name = "Luck Potion",       desc = "x2 luck for 15 min",            boost = "luck",  mult = 2, color = Color3.fromRGB(70, 200, 90) },
	{ id = "luck5",      kind = "product", productId = 0, robux = 99,  section = "Potions", icon = "🌈", name = "Mega Luck Potion",  desc = "x5 luck for 15 min",            boost = "luck",  mult = 5, color = Color3.fromRGB(170, 90, 255) },
	{ id = "money2",     kind = "product", productId = 0, robux = 29,  section = "Potions", icon = "💰", name = "Money Potion",      desc = "x2 money for 15 min",           boost = "money", mult = 2, color = Color3.fromRGB(255, 200, 40) },
	{ id = "power2",     kind = "product", productId = 0, robux = 49,  section = "Potions", icon = "💪", name = "Power Potion",      desc = "Kick x1.5 farther for 15 min",  boost = "power", mult = 1.5, color = Color3.fromRGB(255, 110, 40) },
	{ id = "egg_lucky",  kind = "product", productId = 0, robux = 49,  section = "Lucky Eggs", icon = "🥚", name = "Lucky Egg",      desc = "Next kick catches a rare animal", egg = "rare",   color = Color3.fromRGB(90, 190, 255) },
	{ id = "egg_secret", kind = "product", productId = 0, robux = 149, section = "Lucky Eggs", icon = "🔮", name = "Secret Egg",     desc = "Next kick catches the rarest animal you can reach", egg = "secret", color = Color3.fromRGB(200, 70, 255) },
	{ id = "egg_giant",  kind = "product", productId = 0, robux = 399, section = "Lucky Eggs", icon = "🐲", name = "Giant Egg",      desc = "Next kick catches a GIANT",     egg = "giant",  color = Color3.fromRGB(255, 140, 20) },
	{ id = "cash1", kind = "product", productId = 0, robux = 29,  section = "Packs", icon = "💵", name = "Cash Pack",  desc = "5 min of income",  cash = 300,   minCash = 5000,   color = Color3.fromRGB(60, 200, 90) },
	{ id = "cash2", kind = "product", productId = 0, robux = 69,  section = "Packs", icon = "💰", name = "Cash Pile",  desc = "30 min of income", cash = 1800,  minCash = 35000,  color = Color3.fromRGB(60, 200, 90), tag = "Good Value" },
	{ id = "cash3", kind = "product", productId = 0, robux = 95,  section = "Packs", icon = "🏦", name = "Cash Vault", desc = "1 hour of income", cash = 3600,  minCash = 70000,  color = Color3.fromRGB(60, 200, 90), tag = "Great Value" },
	{ id = "cash4", kind = "product", productId = 0, robux = 229, section = "Packs", icon = "🚚", name = "Cash Truck", desc = "3 hours of income", cash = 10800, minCash = 210000, color = Color3.fromRGB(60, 200, 90), tag = "Most Value" },
	{ id = "pow1",  kind = "product", productId = 0, robux = 35,  section = "Packs", icon = "💪", name = "Power Pack", desc = "+25% strength", strength = 0.25, minStrength = 50,  color = Color3.fromRGB(255, 160, 30) },
	{ id = "pow2",  kind = "product", productId = 0, robux = 79,  section = "Packs", icon = "🏋️", name = "Power Pile", desc = "+75% strength", strength = 0.75, minStrength = 150, color = Color3.fromRGB(255, 160, 30), tag = "Good Value" },
	{ id = "pow3",  kind = "product", productId = 0, robux = 149, section = "Packs", icon = "🦾", name = "Power Mountain", desc = "+150% strength", strength = 1.5, minStrength = 295, color = Color3.fromRGB(255, 160, 30), tag = "Most Value" },
	{ id = "free",  kind = "free", robux = 0, section = "Free Item", icon = "🦊", name = "Free Animal!", desc = "Claim your free Fox!", animal = "fox", color = Color3.fromRGB(40, 140, 255) },
	{ id = "vip",        kind = "pass",    passId = 0,    robux = 199, section = "Gamepasses", icon = "👑", name = "VIP",               desc = "x2 money forever",               color = Color3.fromRGB(255, 190, 30) },
	{ id = "lucky",      kind = "pass",    passId = 0,    robux = 249, section = "Gamepasses", icon = "✨", name = "Lucky Forever",     desc = "x2 luck forever",                color = Color3.fromRGB(120, 230, 120) },
	{ id = "slots",      kind = "pass",    passId = 0,    robux = 149, section = "Gamepasses", icon = "🎒", name = "+2 Pet Slots",      desc = "Carry 2 more animals",           color = Color3.fromRGB(90, 140, 255) },
}
Config.STORE_BY_ID = {}
for _, it in ipairs(Config.STORE) do
	Config.STORE_BY_ID[it.id] = it
end

-- boosts from passes and potions; passes = set of pass ids, boosts = { kind = multiplier } (only active ones)
function Config.storeMult(kind, passes, boosts)
	local m = (boosts and boosts[kind]) or 1
	if kind == "money" and passes and passes.vip then m = m * 2 end
	if kind == "luck" and passes and passes.lucky then m = m * 2 end
	return m
end

-- the Animal Index: finding every animal of a world gives +10% money forever
Config.INDEX_BONUS = 0.1
function Config.indexWorlds()
	local worlds = {}
	for _, z in ipairs(Config.ZONES) do
		table.insert(worlds, { id = z.id, name = z.name, color = z.color, animals = {} })
	end
	table.insert(worlds, { id = "egg", name = "Mystery Egg", color = Color3.fromRGB(150, 80, 255), animals = {} })
	local byId = {}
	for _, w in ipairs(worlds) do
		byId[w.id] = w
	end
	for _, a in ipairs(Config.ANIMALS) do
		if byId[a.zone] then
			table.insert(byId[a.zone].animals, a)
		end
	end
	return worlds
end

function Config.indexDone(world, zoo, giants)
	local n = 0
	for _, a in ipairs(world.animals) do
		if ((zoo or {})[a.id] or 0) > 0 or ((giants or {})[a.id] or 0) > 0 then
			n = n + 1
		end
	end
	return n
end

function Config.indexMult(zoo, giants)
	local m = 1
	for _, w in ipairs(Config.indexWorlds()) do
		if #w.animals > 0 and Config.indexDone(w, zoo, giants) == #w.animals then
			m = m + Config.INDEX_BONUS
		end
	end
	return m
end

function Config.rarity(a)
	if a.zone == "egg" then
		return "Robux", Color3.fromRGB(255, 80, 200)
	elseif a.odds <= 3 then
		return "Common", Color3.fromRGB(200, 200, 210)
	elseif a.odds <= 8 then
		return "Uncommon", Color3.fromRGB(90, 220, 110)
	elseif a.odds <= 25 then
		return "Rare", Color3.fromRGB(70, 150, 255)
	elseif a.odds <= 60 then
		return "Epic", Color3.fromRGB(180, 90, 255)
	end
	return "Legendary", Color3.fromRGB(255, 190, 30)
end

function Config.extraSlots(passes)
	return (passes and passes.slots) and 2 or 0
end

Config.UPGRADE_BY_ID = {}
for _, u in ipairs(Config.UPGRADES) do
	Config.UPGRADE_BY_ID[u.id] = u
end

-- What the animals that follow you add up to.
-- pets: list of animal ids. Returns { mult = power multiplier, abilities = set }
function Config.petEffects(pets)
	local mult, abilities = 1, {}
	local ref = pets and pets.ref
	for _, id in ipairs(pets or {}) do
		local a = Config.ANIMAL_BY_ID[id]
		if a then
			mult = mult + (Config.statsFor(a, ref))
			if a.ability then
				abilities[a.ability] = true
			end
		end
	end
	return { mult = mult, abilities = abilities }
end

-- the giant that walks next to you counts like GIANT_POWER animals on your head
Config.GIANT_POWER = 3
-- zoo/giants (optional) let egg animals know how strong your best animal is
function Config.wornPets(pets, giant, zoo, giants)
	local list = { table.unpack(pets or {}) }
	if giant and Config.ANIMAL_BY_ID[giant] then
		for _ = 1, Config.GIANT_POWER do
			table.insert(list, giant)
		end
	end
	if zoo or giants then
		list.ref = Config.eggRef(zoo, giants)
	end
	return list
end

function Config.kickPower(strength, pets)
	return (10 + strength) * Config.petEffects(pets).mult
end

function Config.maxDistance(power)
	return math.min(Config.MAX_DISTANCE - 15, 52 * (math.max(power, 10) / 10) ^ 0.42)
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
	if fx.abilities.glide then d = d * 1.2 end
	if fx.abilities.storm then d = d * 1.3 end
	if fx.abilities.sunpounce then d = d * 1.3 end
	if fx.abilities.rocket then d = d * 1.5 end
	if fx.abilities.shadow then d = d * 1.4 end
	if fx.abilities.celestial then d = d * 2 end
	return math.clamp(d, 6, Config.MAX_DISTANCE), perfect
end

function Config.incomeMult(pets)
	local ab = Config.petEffects(pets).abilities
	local m = 1
	if ab.piggybank then m = m * 1.2 end
	if ab.king then m = m * 1.5 end
	if ab.stone then m = m * 2 end
	if ab.chomp then m = m * 2.5 end
	if ab.midas then m = m * 3 end
	if ab.celestial then m = m * 5 end
	return m
end

-- how many animals you can carry
function Config.carrySlots(slotsLevel)
	return 3 + (slotsLevel or 0)
end

-- luck with the Lucky Tail ability
function Config.totalLuck(luckLevel, pets)
	local m = Config.luckMult(luckLevel)
	local ab = Config.petEffects(pets).abilities
	if ab.lucky then m = m * 1.5 end
	if ab.shard then m = m * 2 end
	if ab.phase then m = m * 3 end
	if ab.starluck then m = m * 4 end
	if ab.celestial then m = m * 5 end
	return m
end

-- meter speed with Slow and Steady
function Config.totalMeterSpeed(meterLevel, pets)
	local s = Config.meterSpeed(meterLevel)
	local ab = Config.petEffects(pets).abilities
	if ab.calm then s = s * 0.7 end
	if ab.tentacle then s = s * 0.6 end
	return s
end

Config.WALK_SPEED = 16
function Config.walkSpeed(pets)
	return Config.WALK_SPEED * (Config.petEffects(pets).abilities.hop and 1.5 or 1)
end

function Config.zoneAt(dist)
	for i, z in ipairs(Config.ZONES) do
		local nextZ = Config.ZONES[i + 1]
		if dist >= z.from and dist < (nextZ and nextZ.from or z.to) then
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

--------------------------------------------------------------- come-back rewards
-- rewards: cash = seconds of income (at least minCash), strength = fraction of your
-- strength (at least minStrength), boost = a potion for secs seconds
Config.DAILY = {
	{ icon = "💵", text = "1 min of cash",   cash = 60,   minCash = 500 },
	{ icon = "💪", text = "+10% strength",   strength = 0.1, minStrength = 20 },
	{ icon = "💰", text = "5 min of cash",   cash = 300,  minCash = 2500 },
	{ icon = "🍀", text = "Luck x2", boost = "luck", mult = 2, secs = 600 },
	{ icon = "🏦", text = "15 min of cash",  cash = 900,  minCash = 8000 },
	{ icon = "⚡", text = "Power x1.5", boost = "power", mult = 1.5, secs = 900 },
	{ icon = "🎁", text = "1 hour of cash + Money x2", cash = 3600, minCash = 30000, boost = "money", mult = 2, secs = 1200, big = true },
}

-- free gifts for playing: unlock after this many minutes in one visit
Config.GIFTS = {
	{ mins = 1,  icon = "💵", text = "Cash",   cash = 30,  minCash = 200 },
	{ mins = 3,  icon = "💪", text = "Power",  strength = 0.05, minStrength = 10 },
	{ mins = 6,  icon = "💰", text = "Cash",   cash = 120, minCash = 800 },
	{ mins = 10, icon = "🍀", text = "Luck x2", boost = "luck", mult = 2, secs = 300 },
	{ mins = 15, icon = "🏦", text = "Cash",   cash = 300, minCash = 2500 },
	{ mins = 22, icon = "⚡", text = "Power x1.5", boost = "power", mult = 1.5, secs = 600 },
	{ mins = 30, icon = "💎", text = "Big cash", cash = 900, minCash = 8000 },
	{ mins = 45, icon = "🥚", text = "Rare pull", boost = "luck", mult = 5, secs = 300, big = true },
}

-- quests: done one after another, they get harder
Config.QUESTS = {
	{ kind = "kicks",   goal = 3,  text = "Kick 3 balls",                 cash = 60,   minCash = 300 },
	{ kind = "perfect", goal = 1,  text = "Get a PERFECT kick",           strength = 0.1, minStrength = 15 },
	{ kind = "new",     goal = 2,  text = "Find 2 new animals",           cash = 180,  minCash = 1500 },
	{ kind = "dist",    goal = 200, text = "Kick 200 m (Desert)",         boost = "luck", mult = 2, secs = 300 },
	{ kind = "kicks",   goal = 15, text = "Kick 15 balls",                cash = 300,  minCash = 4000 },
	{ kind = "rare",    goal = 1,  text = "Catch a rare animal (1 in 25+)", cash = 600, minCash = 10000 },
	{ kind = "perfect", goal = 5,  text = "Get 5 PERFECT kicks",          strength = 0.2, minStrength = 100 },
	{ kind = "dist",    goal = 650, text = "Kick 650 m (Lava)",           boost = "money", mult = 2, secs = 600 },
	{ kind = "new",     goal = 6,  text = "Find 6 new animals",           cash = 1200, minCash = 50000 },
	{ kind = "kicks",   goal = 50, text = "Kick 50 balls",                cash = 1800, minCash = 100000 },
}
-- after the last quest, these repeat with bigger goals
function Config.quest(i)
	local n = #Config.QUESTS
	local base = Config.QUESTS[((i - 1) % n) + 1]
	local loop = math.floor((i - 1) / n)
	if loop == 0 then
		return base
	end
	local q = {}
	for k, v in pairs(base) do
		q[k] = v
	end
	if q.kind ~= "dist" and q.kind ~= "new" then
		q.goal = q.goal * (loop + 1)
	end
	if q.kind == "new" then
		q.kind, q.goal = "kicks", 20 * (loop + 1)
	end
	if q.kind == "dist" then
		q.goal = math.min(q.goal * (loop + 1), 4000)
	end
	q.text = (q.kind == "kicks" and "Kick %d balls" or q.kind == "perfect" and "Get %d PERFECT kicks" or q.kind == "rare" and "Catch %d rare animals" or "Kick %d m"):format(q.goal)
	return q
end

-- codes players can type for a free reward (once each)
Config.CODES = {
	KICKZOO  = { cash = 300, minCash = 2000, text = "5 min of cash" },
	GIANTS   = { boost = "luck", mult = 2, secs = 900, text = "Luck x2 for 15 min" },
	RELEASE  = { strength = 0.25, minStrength = 50, text = "+25% strength" },
	DRAGON   = { boost = "money", mult = 2, secs = 900, text = "Money x2 for 15 min" },
}

-- rebirth: start over (money and strength) for a bonus that lasts forever
Config.REBIRTH_INCOME = 0.5   -- +50% money per rebirth
Config.REBIRTH_POWER = 0.2    -- +20% kick distance per rebirth
Config.REBIRTH_MINUTES = 30   -- a rebirth also costs at least this many minutes of your zoo income
function Config.rebirthCost(n)
	return 100000 * 25 ^ (n or 0)
end
function Config.rebirthIncome(n)
	return 1 + Config.REBIRTH_INCOME * (n or 0)
end
function Config.rebirthPower(n)
	return 1 + Config.REBIRTH_POWER * (n or 0)
end

-- friends in the same server: +10% money each, up to +50%
Config.FRIEND_BONUS, Config.FRIEND_MAX = 0.1, 5
function Config.friendMult(n)
	return 1 + Config.FRIEND_BONUS * math.min(n or 0, Config.FRIEND_MAX)
end

-- the reward's value for this player, used by the server and to show "+$123" on the client
function Config.rewardCash(r, income)
	return r.cash and math.max(r.minCash or 0, (income or 0) * r.cash) or 0
end
function Config.rewardStrength(r, strength)
	return r.strength and math.max(r.minStrength or 0, (strength or 0) * r.strength) or 0
end

return Config
