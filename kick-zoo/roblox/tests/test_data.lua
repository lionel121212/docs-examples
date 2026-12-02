-- Plain-Lua checks for Kick Zoo's shared modules (run: lua5.1 tests/test_data.lua from roblox/).
-- Roblox types are stubbed just enough for the data modules to load.
Color3 = { fromRGB = function(r, g, b) return { r, g, b } end }
math.clamp = function(x, a, b) return math.max(a, math.min(b, x)) end
local V3 = {}
V3.__index = V3
V3.__add = function(a, b) return setmetatable({ X = a.X + b.X, Y = a.Y + b.Y, Z = a.Z + b.Z }, V3) end
Vector3 = { new = function(x, y, z) return setmetatable({ X = x or 0, Y = y or 0, Z = z or 0 }, V3) end }

local Config = dofile("src/shared/Config.lua")
local ModelData = dofile("src/shared/ModelData.lua")
local AnimData = dofile("src/shared/AnimData.lua")
do -- EggPets adds the Mystery Egg models (it uses Roblox's require on its siblings)
	local realRequire = require
	script = { Parent = { Config = Config, ModelData = ModelData } }
	require = function(m) return m end
	dofile("src/shared/EggPets.lua")
	require, script = realRequire, nil
end

local fails = 0
local function check(cond, msg)
	if not cond then
		fails = fails + 1
		print("FAIL: " .. msg)
	end
end

-- kick pads, balls and the power kick clip
check(#Config.PADS >= 4, "need several kick pads for multiplayer")
check(#Config.PADS == #Config.BASES, "one kick pad per base")
check(Config.padAt(Vector3.new(Config.PADS[4].X, 3, Config.PADS[4].Z)) == 4, "standing on pad 4 in the kick zone")
check(Config.padAt(Vector3.new(Config.BASES[4].x, 3, Config.BASE_Z + 6)) == nil, "the old pad spot at a base is not a pad any more")
for i, p in ipairs(Config.PADS) do
	check(math.abs(p.X) < Config.KICK_ZONE.halfX - 3 and p.Z > Config.KICK_ZONE.minZ and p.Z < Config.KICK_ZONE.maxZ, "pad " .. i .. " is inside the kick zone")
end
check(Config.padAt(Vector3.new(25, 3, 30)) == nil, "far from pads")
for i, b in ipairs(Config.BASES) do
	check(math.abs(b.x) + Config.BASE_WIDTH / 2 <= Config.FIELD_WIDTH / 2 + 100 - 8, "base " .. i .. " fits inside the side cliffs")
	local nb = Config.BASES[i + 1]
	check(not nb or nb.x - b.x - Config.BASE_WIDTH >= 20, "a wide garden between base " .. i .. " and the next one")
	check(Config.baseAt(Vector3.new(b.x, 3, Config.BASE_Z + Config.BASE_DEPTH / 2)) == i, "walking into base " .. i .. " finds it")
	local sp = b.x + Config.BASE_SPAWN.X
	check(Config.baseAt(Vector3.new(sp, 3, Config.BASE_Z + Config.BASE_SPAWN.Z)) == i, "base " .. i .. " spawn is inside it")
end
check(Config.BASE_Z >= 25, "room between the cliff walls and the bases")
check(Config.baseAt(Vector3.new(0, 3, Config.PLAZA_Z)) == nil, "the plaza spawn is not inside a base")
check(Config.baseAt(Vector3.new(0, 3, 5)) == nil, "the kick zone is not inside a base")
check(Config.ROAD_Z > Config.BASE_Z + Config.BASE_DEPTH and Config.ROAD_Z < Config.PLAZA_Z - 10, "road between bases and plaza")
check(AnimData.avatar.PowerKick ~= nil and AnimData.powerKickContact < AnimData.avatar.PowerKick.len, "PowerKick clip + contact")
check(Config.giantChance(1) < 0.01 and Config.giantChance(100000) <= 0.5, "giant chance stays rare and capped")
local lastCost = -1
for _, b in ipairs(Config.BALLS) do
	check(b.cost > lastCost and b.dist >= 1 and b.luck >= 1, "ball " .. b.id .. " cost/bonus order")
	lastCost = b.cost
end

-- every animal in the config has a Blender model with all three clips
for _, a in ipairs(Config.ANIMALS) do
	local m = ModelData.animals[a.id]
	check(m ~= nil, "missing model " .. a.id)
	if m then
		for _, clip in ipairs({ "Idle", "Happy", "Eat" }) do
			check(m.clips[clip] ~= nil, a.id .. " missing clip " .. clip)
		end
		for i, p in ipairs(m.parts) do
			check(p.b >= 0 and p.b <= #m.bones, a.id .. " part " .. i .. " has bad bone")
			check(#p.cf == 7 and #p.s == 3 and #p.c == 3, a.id .. " part " .. i .. " malformed")
		end
		for name, clip in pairs(m.clips) do
			for bone, samples in pairs(clip.t) do
				check(#samples == clip.n, a.id .. "." .. name .. " bone " .. bone .. " sample count")
			end
		end
	end
	local zoneOk = a.zone == "egg"
	for _, z in ipairs(Config.ZONES) do
		if z.id == a.zone then zoneOk = true end
	end
	check(zoneOk, a.id .. " has unknown zone")
end

-- the Happy clip is a jump in place: the root goes UP (Roblox +Y) and doesn't slide sideways
for _, a in ipairs(Config.ANIMALS) do
	local m = ModelData.animals[a.id]
	local root = m and m.clips.Happy.t[1]
	if root then
		local maxY, maxSide = 0, 0
		for _, s in ipairs(root) do
			maxY = math.max(maxY, s[2])
			maxSide = math.max(maxSide, math.abs(s[1]), math.abs(s[3]))
		end
		check(maxY > 1 and maxSide < 0.2, a.id .. " Happy should jump straight up (up " .. maxY .. ", sideways " .. maxSide .. ")")
	end
end

-- every zone prop exists
for _, z in ipairs(Config.ZONES) do
	for _, name in ipairs(z.props) do
		check(ModelData.props[name] ~= nil and #ModelData.props[name].parts > 0, "missing prop " .. name)
	end
end

-- avatar clips use real R15 Motor6D names
local R15 = { Root = 1, Waist = 1, Neck = 1, LeftShoulder = 1, LeftElbow = 1, LeftWrist = 1, RightShoulder = 1,
	RightElbow = 1, RightWrist = 1, LeftHip = 1, LeftKnee = 1, LeftAnkle = 1, RightHip = 1, RightKnee = 1, RightAnkle = 1 }
for _, clip in ipairs({ "Kick", "Cheer" }) do
	local c = AnimData.avatar[clip]
	check(c ~= nil, "missing avatar clip " .. clip)
	for joint, frames in pairs(c.j) do
		check(R15[joint] ~= nil, "not an R15 joint: " .. joint)
		check(#frames == c.n, clip .. "." .. joint .. " frame count")
	end
end
check(AnimData.kickContact > 0 and AnimData.kickContact < AnimData.avatar.Kick.len, "kick contact inside the clip")

-- the treadmill prop and the Run clip exist
check(ModelData.props.Treadmill ~= nil, "missing Treadmill prop")
check(AnimData.avatar.Run ~= nil, "missing Run clip")
for _, a in ipairs(Config.ANIMALS) do
	check(a.power and a.power > 0, a.id .. " has no power")
	check(a.ability == nil or Config.ABILITIES[a.ability] ~= nil, a.id .. " unknown ability")
end

-- balance: the first kick stays in the meadow, lots of strength + strong pets reach cosmic
local d0 = Config.kickDistance(1, 0, {})
check(Config.zoneAt(d0).id == "meadow", "first perfect kick should land in the meadow, got " .. d0)
local dc = Config.kickDistance(1, 20000, { "unicorn", "dragon", "lion" })
check(dc >= 560, "strong pets reach cosmic or farther, got " .. dc)
local dv = Config.kickDistance(1, 200000, { "mecha_rex", "phoenix", "void_cat" })
check(Config.zoneAt(dv).id == "void", "the best pets reach the Neon Void, got " .. dv)
check(Config.ZONES[#Config.ZONES].to >= Config.MAX_DISTANCE, "zones cover the whole field")
for i = 2, #Config.ZONES do
	check(Config.ZONES[i].from == Config.ZONES[i - 1].to + Config.ZONE_GAP, "a river between the worlds " .. Config.ZONES[i].id)
	check(Config.zoneAt(Config.ZONES[i].from - 5).id == Config.ZONES[i - 1].id, "the river counts for the world before it")
end
check(Config.kickDistance(0, 0, {}) >= 6, "weakest kick is at least 6 m")
check(Config.kickDistance(1, 100, { "chick" }) > Config.kickDistance(1, 100, {}), "a carried animal adds power")
check(Config.walkSpeed({ "bunny" }) > Config.walkSpeed({}), "bunny hop is faster")
check(Config.totalLuck(0, { "fox" }) > Config.totalLuck(0, {}), "fox is lucky")
check(Config.incomeMult({ "lion" }) == 1.5, "lion roar")
check(Config.carrySlots(0) == 3, "carry 3 to start")
check(Config.format(1234) == "1.23K" and Config.format(999) == "999" and Config.format(2500000) == "2.50M", "number format")

-- how much strength reaches each zone (no pets)
local seen = {}
for _, s in ipairs({ 0, 10, 50, 100, 300, 1000, 3000, 10000, 30000, 100000 }) do
	local z = Config.zoneAt(Config.kickDistance(1, s, {})).id
	if not seen[z] then
		seen[z] = true
		print(string.format("strength %6d -> perfect kick %4d m (%s)", s, math.floor(Config.kickDistance(1, s, {})), z))
	end
end

-- Robux store: every item has a price and does something
for _, it in ipairs(Config.STORE) do
	check((it.robux > 0 and (it.kind == "pass" or it.kind == "product")) or it.kind == "free", it.id .. " store item")
	check(it.kind == "pass" or it.boost or it.egg or it.cash or it.hatch or it.strength or it.animal, it.id .. " does nothing")
end
check(Config.storeMult("money", { vip = true }, { money = 2 }) == 4, "vip and money potion stack")
check(Config.storeMult("luck", {}, {}) == 1, "no boost is x1")
check(Config.carrySlots(Config.extraSlots({ slots = true })) == 5, "slots pass")
-- Mystery Egg: chances add up to 100 and egg animals beat your best animal
local total = 0
for _, a in ipairs(Config.EGG_PETS) do total = total + a.chance end
check(#Config.EGG_PETS == 4 and total == 100, "egg chances add up to 100")
local ref = Config.eggRef({ dragon = 1, chick = 3, golden_lion = 2 }, {})
check(ref.power == 12 and ref.income == 12000, "best non-egg animal is the dragon")
local pw = Config.statsFor(Config.ANIMAL_BY_ID.shadow_wolf, ref)
check(math.abs(pw - 14.4) < 1e-6, "shadow wolf is 20% stronger than the dragon")
check(Config.rollEgg(0).id == "shadow_wolf" and Config.rollEgg(0.999).id == "celestial_dragon", "egg roll")
local worn = Config.wornPets({ "golden_lion" }, nil, { dragon = 1 }, {})
check(Config.petEffects(worn).mult > 1 + 12, "egg animal power grows with your zoo")

-- come-back rewards, quests, rebirth
check(#Config.DAILY == 7, "7 daily rewards")
for i = 1, 40 do
	local q = Config.quest(i)
	check(q and q.goal and q.goal > 0 and type(q.text) == "string", "quest " .. i .. " is valid")
	check(q.cash or q.strength or q.boost, "quest " .. i .. " has a reward")
end
check(Config.rebirthCost(1) > Config.rebirthCost(0), "rebirths get more expensive")
check(Config.rebirthIncome(2) == 2, "2 rebirths = money x2")
check(Config.friendMult(10) == 1.5, "friend bonus is capped at +50%")
check(Config.rewardCash({ cash = 60, minCash = 500 }, 1) == 500, "reward cash has a minimum")
for code, r in pairs(Config.CODES) do
	check(code == string.upper(code) and r.text, "code " .. code .. " is upper case with a text")
end

-- smooth Blender decorations (DecorData is generated by blender/decor.py)
local DecorData = dofile("src/shared/DecorData.lua")
for _, name in ipairs({ "OakTree", "PineTree", "Bush", "Rocks", "Flowers", "Mushrooms", "Fence", "Sign", "Bridge" }) do
	local parts = DecorData[name]
	check(parts and #parts >= 2, "decor " .. name .. " has parts")
	for _, p in ipairs(parts or {}) do
		check(#p.c == 3 and #p.s == 3 and p.s[1] > 0 and p.s[2] > 0 and p.s[3] > 0, "decor " .. name .. "." .. p.name .. " has a size")
		check(type(p.mesh) == "string", "decor " .. name .. "." .. p.name .. " has a mesh field")
	end
end
local board
for _, p in ipairs(DecorData.Sign) do
	if p.name == "Board" then board = p end
end
check(board and board.c[3] - board.s[3] / 2 < 0, "the sign board faces -Z (its front is the text side)")

print(fails == 0 and "ALL CHECKS PASSED" or (fails .. " CHECK(S) FAILED"))
os.exit(fails == 0 and 0 or 1)
