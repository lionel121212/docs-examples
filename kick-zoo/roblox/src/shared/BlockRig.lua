-- Kick Zoo: builds the Blender-made block models out of Parts and plays their
-- Blender animation clips (exported by blender/export_roblox.py into ModelData).
--
-- Every part is anchored and follows one Blender bone:
--   part.CFrame = rig.CFrame * boneDelta(clip, time) * part.rest
local BlockRig = {}
BlockRig.__index = BlockRig

local IDENTITY = CFrame.new()
local live = {}

local function toCF(t)
	return CFrame.new(t[1], t[2], t[3], t[4], t[5], t[6], t[7])
end
BlockRig.toCF = toCF

local ACCENT = "255,0,255" -- Blender placeholder colour, replaced by opts.accent

local function scaled(cf, s)
	if s == 1 then
		return cf
	end
	return CFrame.new(cf.Position * s) * cf.Rotation
end

local function makePart(p, parent, s, accent)
	s = s or 1
	local part = Instance.new("Part")
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Size = Vector3.new(math.max(p.s[1] * s, 0.05), math.max(p.s[2] * s, 0.05), math.max(p.s[3] * s, 0.05))
	local key = p.c[1] .. "," .. p.c[2] .. "," .. p.c[3]
	if accent and key == ACCENT then
		part.Color = accent
	else
		part.Color = Color3.fromRGB(p.c[1], p.c[2], p.c[3])
	end
	part.Material = p.n and Enum.Material.Neon or Enum.Material.Plastic
	-- toy-brick look: studs on the top and bottom of every block
	part.TopSurface = Enum.SurfaceType.Studs
	part.BottomSurface = Enum.SurfaceType.Inlet
	part.Parent = parent
	return part
end

local STUD_FACES = { "TopSurface", "BottomSurface", "FrontSurface", "BackSurface", "LeftSurface", "RightSurface" }

-- give a part the blocky toy-brick look: plastic with studs on every face
function BlockRig.studify(part)
	if part.Material ~= Enum.Material.Neon then
		part.Material = Enum.Material.Plastic
	end
	for _, f in ipairs(STUD_FACES) do
		part[f] = Enum.SurfaceType.Studs
	end
end

-- A model that never moves (trees, rocks, treadmills...).
-- opts: accent (Color3), collide (bool), scale (number), studs (bool)
function BlockRig.buildStatic(data, cframe, parent, name, opts)
	opts = opts or {}
	local s = opts.scale or 1
	local model = Instance.new("Model")
	model.Name = name or "Prop"
	for _, p in ipairs(data.parts) do
		local part = makePart(p, model, s, opts.accent)
		part.CFrame = cframe * scaled(toCF(p.cf), s)
		if opts.collide then
			part.CanCollide = true
			part.CanQuery = true
		end
		if opts.studs then
			BlockRig.studify(part)
		end
	end
	model.Parent = parent
	return model
end

-- Convert a clip's sample lists to CFrames once, the first time it is used.
local function prepare(clip)
	if clip._cf then
		return clip._cf
	end
	local out = {}
	for bone, samples in pairs(clip.t) do
		local list = {}
		for i, s in ipairs(samples) do
			list[i] = toCF(s)
		end
		out[bone] = list
	end
	clip._cf = out
	return out
end

local function sample(clip, bone, time)
	local tracks = prepare(clip)
	local list = tracks[bone]
	if not list then
		return IDENTITY
	end
	local f = time * clip.fps
	local i = math.floor(f)
	local a = f - i
	local n = #list
	local c1 = list[math.clamp(i + 1, 1, n)]
	local c2 = list[math.clamp(i + 2, 1, n)]
	return c1:Lerp(c2, a)
end

-- An animated model (animals). opts: scale (number), outline (Color3)
function BlockRig.new(data, parent, name, opts)
	opts = opts or {}
	local self = setmetatable({}, BlockRig)
	self.data = data
	self.scale = opts.scale or 1
	self.model = Instance.new("Model")
	self.model.Name = name or "Rig"
	self.parts = {}
	self.rest = {}
	self.bone = {}
	self.cframes = {}
	for i, p in ipairs(data.parts) do
		self.parts[i] = makePart(p, self.model, self.scale)
		self.rest[i] = scaled(toCF(p.cf), self.scale)
		self.bone[i] = p.b
		self.cframes[i] = self.rest[i]
	end
	self.CFrame = IDENTITY
	if opts.outline then
		local h = Instance.new("Highlight")
		h.FillTransparency = 1
		h.OutlineColor = opts.outline
		h.OutlineTransparency = 0
		h.DepthMode = Enum.HighlightDepthMode.Occluded
		h.Parent = self.model
	end
	if data.fancy then
		BlockRig.addSparkle(self.model, Color3.fromRGB(data.fancy[1], data.fancy[2], data.fancy[3]))
	end
	self.model.Parent = parent
	self.cur = nil
	self.prev = nil
	live[self] = true
	self:update(0)
	return self
end

function BlockRig:setCFrame(cf)
	self.CFrame = cf
end

-- opts: loop (default true), fade (seconds), speed
function BlockRig:play(name, opts)
	opts = opts or {}
	local clip = self.data.clips[name]
	if not clip then
		return
	end
	local fade = opts.fade or 0.15
	if self.cur and fade > 0 then
		self.prev = { clip = self.cur.clip, time = self.cur.time, loop = self.cur.loop, speed = self.cur.speed }
		self.fade = fade
		self.fadeT = 0
	else
		self.prev = nil
	end
	self.cur = { clip = clip, time = 0, loop = opts.loop ~= false, speed = opts.speed or 1, name = name }
end

function BlockRig:isPlaying(name)
	return self.cur ~= nil and self.cur.name == name and (self.cur.loop or self.cur.time < self.cur.clip.len)
end

local function advance(state, dt)
	state.time = state.time + dt * state.speed
	local len = state.clip.len
	if state.loop and len > 0 then
		state.time = state.time % len
	elseif state.time > len then
		state.time = len
	end
end

function BlockRig:update(dt)
	local boneCF = {}
	local cur, prev = self.cur, self.prev
	if cur then
		advance(cur, dt)
	end
	local w = 1
	if prev then
		advance(prev, dt)
		self.fadeT = self.fadeT + dt
		w = math.clamp(self.fadeT / self.fade, 0, 1)
		if w >= 1 then
			self.prev = nil
			prev = nil
		end
	end
	for i = 1, #self.parts do
		local b = self.bone[i]
		local d = boneCF[b]
		if d == nil then
			if b == 0 or not cur then
				d = IDENTITY
			else
				d = sample(cur.clip, b, cur.time)
				if prev then
					d = sample(prev.clip, b, prev.time):Lerp(d, w)
				end
				d = scaled(d, self.scale)
			end
			boneCF[b] = d
		end
		self.cframes[i] = self.CFrame * d * self.rest[i]
	end
	workspace:BulkMoveTo(self.parts, self.cframes, Enum.BulkMoveMode.FireCFrameChanged)
end

function BlockRig:destroy()
	live[self] = nil
	self.model:Destroy()
end

function BlockRig.stepAll(dt)
	for rig in pairs(live) do
		if rig.model.Parent then
			rig:update(dt)
		else
			live[rig] = nil
		end
	end
end

-- A chunky block egg: bumpy two-tone blocks with glowing bits, a frosting cap with a
-- crystal crown and a band with diamond gems and drips. Centered on cf, about 4 studs tall.
-- a = shell, b = glow/gems, step = block size (smaller = more detail)
function BlockRig.egg(parent, cf, a, b, step)
	local v = step or 0.25
	local model = Instance.new("Model")
	model.Name = "Egg"
	local H, R = 3.9, 1.62
	local function radius(y)
		local t = y / (H / 2)
		if t <= -1 or t >= 1 then
			return 0
		end
		return R * math.sqrt(1 - t * t) * (1 - 0.12 * t)
	end
	local function inside(x, y, z)
		local r = radius(y)
		return x * x + z * z <= r * r
	end
	local function noise(x, y, z, f)
		return math.sin(x * f + 1.3) * math.sin(y * f * 1.7 + 0.4) * math.sin(z * f + 2.1)
	end
	local function hash(ix, iy, iz)
		return (math.abs(math.sin(ix * 12.9898 + iy * 78.233 + iz * 37.719)) * 43758.5453) % 1
	end
	local function cube(size, at, color, neon)
		local part = Instance.new("Part")
		part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch = true, false, false, false
		part.Size = size
		part.CFrame = cf * at
		part.Color = color
		part.Material = neon and Enum.Material.Neon or Enum.Material.SmoothPlastic
		part.Parent = model
		return part
	end
	local dark = a:Lerp(Color3.new(0, 0, 0), 0.25)
	local pale = a:Lerp(Color3.new(1, 1, 1), 0.45)
	local cream = Color3.fromRGB(255, 240, 250)
	local bandY = -0.15
	local n = math.ceil(R / v) + 1
	local ny = math.ceil(H / 2 / v) + 1
	for iy = -ny, ny do
		local y = iy * v
		for ix = -n, n do
			for iz = -n, n do
				local x, z = ix * v, iz * v
				if inside(x, y, z) and not (inside(x + v, y, z) and inside(x - v, y, z) and inside(x, y + v, z) and inside(x, y - v, z) and inside(x, y, z + v) and inside(x, y, z - v)) then
					local h = hash(ix, iy, iz)
					local r = math.sqrt(x * x + z * z)
					local out = r > 0.01 and Vector3.new(x / r, 0, z / r) or Vector3.new(0, 1, 0)
					local bump = (h > 0.6) and v * 0.35 or 0 -- some blocks stick out a little
					local pos = Vector3.new(x, y, z) + out * bump
					local color, neon = a, false
					local top = y > H / 2 - 0.75 + 0.15 * math.sin(math.atan2(z, x) * 5)
					if top then
						color = cream:Lerp(Color3.new(1, 1, 1), h * 0.5) -- frosting cap
					elseif math.abs(y - bandY) < 0.24 then
						color = cream -- the band
						pos = pos + out * 0.1
					elseif h < 0.07 then
						color, neon = b, true
					elseif noise(x, y, z, 2.2) > 0.1 then
						color = pale
					elseif noise(x, y, z, 3.1) < -0.25 then
						color = dark
					end
					-- light from the upper left makes the shape read as round
					if not neon then
						local lit = math.clamp(0.5 + 0.35 * (y / H) - 0.25 * (x / R) + 0.1 * (z / R), 0, 1)
						color = color:Lerp(Color3.new(0, 0, 0), (1 - lit) * 0.35)
					end
					local sz = v * (1 + (h > 0.85 and 0.25 or 0))
					cube(Vector3.new(sz, sz, sz), CFrame.new(pos), color, neon)
				end
			end
		end
	end
	-- diamond gems on the band and little drips under it
	for k = 0, 3 do
		local ang = k * math.pi / 2 + math.pi / 4
		local r = radius(bandY) + 0.18
		local at = CFrame.new(math.cos(ang) * r, bandY, math.sin(ang) * r) * CFrame.Angles(0, -ang + math.pi / 2, 0)
		cube(Vector3.new(0.62, 0.62, 0.18), at * CFrame.Angles(0, 0, math.rad(45)), cream)
		cube(Vector3.new(0.42, 0.42, 0.22), at * CFrame.Angles(0, 0, math.rad(45)), b, true)
	end
	for k = 0, 13 do
		local ang = k * math.pi / 7 + 0.2
		local len = 0.25 + 0.3 * hash(k, 3, 7)
		local r = radius(bandY - 0.3) + 0.08
		cube(Vector3.new(0.16, len, 0.16), CFrame.new(math.cos(ang) * r, bandY - 0.24 - len / 2, math.sin(ang) * r), cream)
	end
	-- a crystal crown on top
	for k, c in ipairs({ { 0, 0.9, 0 }, { -0.28, 0.65, -20 }, { 0.28, 0.65, 20 }, { 0, 0.6, 0 } }) do
		local zoff = k == 4 and 0.25 or 0
		cube(Vector3.new(0.22, c[2], 0.22), CFrame.new(c[1], H / 2 + c[2] / 2 - 0.05, zoff) * CFrame.Angles(0, 0, math.rad(c[3])) * CFrame.Angles(0, math.rad(45), 0), b, true)
	end
	model.WorldPivot = cf
	model.Parent = parent
	return model
end

-- the stand under a shop egg: a bowl with a glowing pool, a frosting rim and a swirl
function BlockRig.eggStand(parent, cf, a, b)
	local model = Instance.new("Model")
	model.Name = "EggStand"
	local function cyl(size, at, color, neon)
		local part = Instance.new("Part")
		part.Shape = Enum.PartType.Cylinder
		part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch = true, false, false, false
		part.Size = size
		part.CFrame = cf * at * CFrame.Angles(0, 0, math.pi / 2)
		part.Color = color
		part.Material = neon and Enum.Material.Neon or Enum.Material.SmoothPlastic
		part.Parent = model
		return part
	end
	cyl(Vector3.new(0.8, 4.6, 4.6), CFrame.new(0, -0.4, 0), a:Lerp(Color3.new(0, 0, 0), 0.2))
	cyl(Vector3.new(0.5, 4.9, 4.9), CFrame.new(0, 0.1, 0), Color3.fromRGB(255, 240, 250))
	cyl(Vector3.new(0.55, 3.9, 3.9), CFrame.new(0, 0.14, 0), b, true)
	-- frosting blobs on the rim
	for k = 0, 15 do
		local ang = k * math.pi / 8
		local ball = Instance.new("Part")
		ball.Shape = Enum.PartType.Ball
		ball.Anchored, ball.CanCollide, ball.CanQuery, ball.CanTouch = true, false, false, false
		local d = 0.55 + 0.2 * (k % 3) / 2
		ball.Size = Vector3.new(d, d, d)
		ball.CFrame = cf * CFrame.new(math.cos(ang) * 2.3, 0.35, math.sin(ang) * 2.3)
		ball.Color = Color3.fromRGB(255, 245, 252)
		ball.Material = Enum.Material.SmoothPlastic
		ball.Parent = model
	end
	-- a glowing swirl that wraps around the egg
	for k = 0, 22 do
		local t = k / 22
		local ang = math.rad(-40) + t * math.rad(200)
		local r = 2.5 - t * 0.4
		local seg = Instance.new("Part")
		seg.Anchored, seg.CanCollide, seg.CanQuery, seg.CanTouch = true, false, false, false
		local w = 0.42 * (1 - t * 0.7)
		seg.Size = Vector3.new(w, w, 0.5)
		seg.CFrame = cf * CFrame.new(math.cos(ang) * r, 0.5 + t * 2.4, math.sin(ang) * r) * CFrame.Angles(0, -ang, 0)
		seg.Color = b:Lerp(Color3.new(1, 1, 1), t * 0.6)
		seg.Material = Enum.Material.Neon
		seg.Transparency = t * 0.3
		seg.Parent = model
	end
	model.WorldPivot = cf
	model.Parent = parent
	return model
end

-- add sparkles and a soft light to a fancy (shop) animal
function BlockRig.addSparkle(model, color)
	local biggest, vol = nil, 0
	for _, p in ipairs(model:GetChildren()) do
		if p:IsA("BasePart") and p.Size.X * p.Size.Y * p.Size.Z > vol then
			biggest, vol = p, p.Size.X * p.Size.Y * p.Size.Z
		end
	end
	if not biggest then
		return
	end
	local pe = Instance.new("ParticleEmitter")
	pe.Name = "FancySparkle"
	pe.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	pe.Color = ColorSequence.new(color, Color3.new(1, 1, 1))
	pe.LightEmission = 1
	pe.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(1, 0) })
	pe.Lifetime = NumberRange.new(0.8, 1.4)
	pe.Rate = 8
	pe.Speed = NumberRange.new(0.5, 1.5)
	pe.SpreadAngle = Vector2.new(180, 180)
	pe.Parent = biggest
	local light = Instance.new("PointLight")
	light.Color = color
	light.Range = 10
	light.Brightness = 1.2
	light.Parent = biggest
end

return BlockRig
