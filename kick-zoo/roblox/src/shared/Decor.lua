-- Kick Zoo - smooth map decorations (trees, bushes, rocks, flowers, mushrooms, fences,
-- signs, bridges) modelled in Blender (kick-zoo/blender/decor.py) and uploaded as meshes.
--
-- Decor.place(name, cframe, parent, scale, fallback) returns a Model right away (it never
-- yields, so the map can be built before players join). The meshes load in the background
-- once and fill every placed model. If a mesh is missing or fails to load, fallback(model)
-- builds the old brick version into the same model instead.
local AssetService = game:GetService("AssetService")

local DecorData = require(script.Parent.DecorData)

local Decor = {}

-- parts players can bump into; everything else (leaves, petals, apples...) is walk-through
local SOLID = { Bark = true, Rock = true, RockDark = true, Wood = true, WoodDark = true, Board = true }
-- precise collision for the bridge deck so players can walk over the arch
local PRECISE = { Bridge = { Wood = true, WoodDark = true } }

local meshes = {}      -- [meshId] = MeshPart template, or false if it failed
local state = "idle"   -- idle -> loading -> ready
local queue = {}

local function hasMeshes(name)
	local data = DecorData[name]
	if not data then
		return false
	end
	for _, p in ipairs(data) do
		if p.mesh == nil or p.mesh == "" then
			return false
		end
	end
	return true
end

local function loadMesh(name, p)
	if meshes[p.mesh] ~= nil then
		return meshes[p.mesh]
	end
	local precise = PRECISE[name] and PRECISE[name][p.name]
	local ok, mp = pcall(function()
		return AssetService:CreateMeshPartAsync(p.mesh, {
			CollisionFidelity = precise and Enum.CollisionFidelity.PreciseConvexDecomposition or Enum.CollisionFidelity.Hull,
			RenderFidelity = Enum.RenderFidelity.Automatic,
		})
	end)
	if not ok or not mp then
		warn("[Decor] mesh failed to load", name, p.name, p.mesh, mp)
		meshes[p.mesh] = false
		return false
	end
	mp.Anchored = true
	mp.Material = Enum.Material.SmoothPlastic
	mp.TopSurface = Enum.SurfaceType.Smooth
	mp.BottomSurface = Enum.SurfaceType.Smooth
	meshes[p.mesh] = mp
	return mp
end

-- copy the prop's parts into model, scaled about the prop's foot and placed at cf
local function fill(model, name, cf, scale)
	for _, p in ipairs(DecorData[name]) do
		local src = meshes[p.mesh]
		if not src then
			return false
		end
		local part = src:Clone()
		part.Name = p.name
		part.Size = Vector3.new(p.s[1], p.s[2], p.s[3]) * scale
		part.CFrame = cf * CFrame.new(Vector3.new(p.c[1], p.c[2], p.c[3]) * scale)
		part.Color = Color3.fromRGB(p.color[1], p.color[2], p.color[3])
		part.CanCollide = SOLID[p.name] == true
		part.CanTouch = false
		part.CanQuery = SOLID[p.name] == true
		part.CastShadow = true
		part.Parent = model
	end
	model.WorldPivot = cf
	return true
end

local function loadAll()
	state = "loading"
	task.spawn(function()
		for name, data in pairs(DecorData) do
			if hasMeshes(name) then
				for _, p in ipairs(data) do
					loadMesh(name, p)
				end
			end
		end
		state = "ready"
		local q = queue
		queue = {}
		for i, job in ipairs(q) do
			if job.model.Parent then
				local ok = hasMeshes(job.name) and fill(job.model, job.name, job.cf, job.scale)
				if not ok then
					job.model:ClearAllChildren()
					if job.fallback then
						job.fallback(job.model)
					end
				end
			end
			if i % 40 == 0 then
				task.wait()
			end
		end
	end)
end

-- the layout entry of one part of a prop (centre c and size s in studs at scale 1)
function Decor.part(name, partName)
	for _, p in ipairs(DecorData[name] or {}) do
		if p.name == partName then
			return p
		end
	end
	return nil
end

-- true when this prop has uploaded meshes (it may still be loading)
function Decor.has(name)
	return hasMeshes(name)
end

function Decor.place(name, cf, parent, scale, fallback)
	scale = scale or 1
	local model = Instance.new("Model")
	model.Name = name
	model.WorldPivot = cf
	model.Parent = parent
	if not hasMeshes(name) then
		if fallback then
			fallback(model)
		end
		return model
	end
	if state == "ready" then
		if not fill(model, name, cf, scale) then
			model:ClearAllChildren()
			if fallback then
				fallback(model)
			end
		end
		return model
	end
	table.insert(queue, { model = model, name = name, cf = cf, scale = scale, fallback = fallback })
	if state == "idle" then
		loadAll()
	end
	return model
end

return Decor
