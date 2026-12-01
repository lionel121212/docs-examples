-- Mystery Egg animals reuse another animal's model in new colors (shadow, gold, galaxy, celestial).
-- Requiring this module adds them to ModelData.animals.
local Shared = script and script.Parent
local Config = require(Shared.Config)
local ModelData = require(Shared.ModelData)

local function deepCopy(t)
	if type(t) ~= "table" then
		return t
	end
	local out = {}
	for k, v in pairs(t) do
		out[k] = deepCopy(v)
	end
	return out
end

local EggPets = {}

-- dark..light gradient by brightness; eyes (very dark or very light parts) keep their color
function EggPets.recolor(model, palette)
	local m = deepCopy(model)
	local dark, light = palette[1], palette[2]
	for _, p in ipairs(m.parts) do
		local r, g, b = p.c[1], p.c[2], p.c[3]
		local lum = (0.3 * r + 0.59 * g + 0.11 * b) / 255
		local tiny = math.max(p.s[1], p.s[2], p.s[3]) < 0.45 -- eyes and other small details keep their color
		if not (tiny and (lum <= 0.1 or lum >= 0.9)) then
			local t = math.clamp((lum - 0.05) / 0.9, 0, 1)
			p.c = {
				math.floor(dark[1] + (light[1] - dark[1]) * t + 0.5),
				math.floor(dark[2] + (light[2] - dark[2]) * t + 0.5),
				math.floor(dark[3] + (light[3] - dark[3]) * t + 0.5),
			}
		end
	end
	return m
end

-- shop animals are fancier than normal ones: their brightest blocks glow and they wear a crown
function EggPets.fancy(m, palette)
	local light = palette[2]
	local lums = {}
	for _, p in ipairs(m.parts) do
		table.insert(lums, (0.3 * p.c[1] + 0.59 * p.c[2] + 0.11 * p.c[3]) / 255)
	end
	local sorted = {}
	for i, l in ipairs(lums) do
		sorted[i] = l
	end
	table.sort(sorted)
	local cut = sorted[math.max(1, math.floor(#sorted * 0.85))]
	for i, p in ipairs(m.parts) do
		local tiny = math.max(p.s[1], p.s[2], p.s[3]) < 0.45
		if lums[i] >= cut and not tiny then
			p.n = true
		end
	end
	-- the crown sits on the head bone, on top of the head blocks
	local head
	for i, b in ipairs(m.bones or {}) do
		if b == "head" then
			head = i
		end
	end
	if head then
		local lo, hi = Vector3.new(1e9, 1e9, 1e9), Vector3.new(-1e9, -1e9, -1e9)
		for _, p in ipairs(m.parts) do
			if p.b == head then
				local c = Vector3.new(p.cf[1], p.cf[2], p.cf[3])
				local h = Vector3.new(p.s[1], p.s[2], p.s[3]) / 2
				lo = lo:Min(c - h)
				hi = hi:Max(c + h)
			end
		end
		if hi.Y > lo.Y then
			local cx, cz, top = (lo.X + hi.X) / 2, (lo.Z + hi.Z) / 2, hi.Y
			local w = math.max(0.9, math.min(hi.X - lo.X, hi.Z - lo.Z) * 0.55)
			local gold = { 255, 214, 60 }
			table.insert(m.parts, { b = head, cf = { cx, top + 0.12, cz, 0, 0, 0, 1 }, s = { w, 0.24, w }, c = gold, n = false })
			for k = 0, 3 do
				local a = k * math.pi / 2 + math.pi / 4
				local r = w * 0.42
				table.insert(m.parts, { b = head, cf = { cx + math.cos(a) * r, top + 0.42, cz + math.sin(a) * r, 0, 0, 0, 1 }, s = { 0.22, 0.4, 0.22 }, c = gold, n = false })
			end
			table.insert(m.parts, { b = head, cf = { cx, top + 0.36, cz, 0, 0, 0, 1 }, s = { 0.3, 0.3, 0.3 }, c = { light[1], light[2], light[3] }, n = true })
		end
	end
	m.fancy = { light[1], light[2], light[3] }
	return m
end

function EggPets.install(data)
	for _, a in ipairs(Config.ANIMALS) do
		local base = a.base and a.palette and data.animals[a.base]
		if base and not data.animals[a.id] then
			data.animals[a.id] = EggPets.recolor(base, a.palette)
			if a.zone == "egg" then
				EggPets.fancy(data.animals[a.id], a.palette)
			end
		end
	end
end

EggPets.install(ModelData)
return EggPets
