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

function EggPets.install(data)
	for _, a in ipairs(Config.ANIMALS) do
		local base = a.base and a.palette and data.animals[a.base]
		if base and not data.animals[a.id] then
			data.animals[a.id] = EggPets.recolor(base, a.palette)
		end
	end
end

EggPets.install(ModelData)
return EggPets
