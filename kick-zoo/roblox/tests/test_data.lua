-- Plain-Lua checks for Kick Zoo's shared modules (run: lua5.1 tests/test_data.lua from roblox/).
-- Roblox types are stubbed just enough for the data modules to load.
Color3 = { fromRGB = function(r, g, b) return { r, g, b } end }
math.clamp = function(x, a, b) return math.max(a, math.min(b, x)) end

local Config = dofile("src/shared/Config.lua")
local ModelData = dofile("src/shared/ModelData.lua")
local AnimData = dofile("src/shared/AnimData.lua")

local fails = 0
local function check(cond, msg)
	if not cond then
		fails = fails + 1
		print("FAIL: " .. msg)
	end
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
	local zoneOk = false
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

-- balance: the first kick stays in the meadow, max upgrades can reach the cosmic zone
local d0 = Config.kickDistance(1, 0)
check(Config.zoneAt(d0).id == "meadow", "first perfect kick should land in the meadow, got " .. d0)
check(Config.zoneAt(Config.kickDistance(1, 40)).id == "cosmic", "max kick power reaches cosmic")
check(Config.kickDistance(0, 0) >= 6, "weakest kick is at least 6 m")
check(Config.format(1234) == "1.23K" and Config.format(999) == "999" and Config.format(2500000) == "2.50M", "number format")

-- each level of kick power (from 0) unlocks which zone?
local seen = {}
for l = 0, 40 do
	local z = Config.zoneAt(Config.kickDistance(1, l)).id
	if not seen[z] then
		seen[z] = true
		print(string.format("kick power level %2d (cost $%s) -> reaches %s", l, Config.format(Config.UPGRADES[1].cost(l)), z))
	end
end

print(fails == 0 and "ALL CHECKS PASSED" or (fails .. " CHECK(S) FAILED"))
os.exit(fails == 0 and 0 or 1)
