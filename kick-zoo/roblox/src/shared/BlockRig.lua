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

-- A toy egg made of stacked round bricks with glowing spots. Returns a Model
-- centered on cf (about 4 studs tall). colors: a (shell), b (spots)
function BlockRig.egg(parent, cf, a, b)
	local model = Instance.new("Model")
	model.Name = "Egg"
	local H, R = 4, 1.45
	local layers = 14
	for i = 0, layers - 1 do
		local y0 = i / layers
		local y = (i + 0.5) / layers
		-- egg profile: wider below the middle, narrow at the top
		local t = y * 2 - 1
		local r = R * math.sqrt(math.max(0, 1 - t * t)) * (1 - 0.18 * t)
		r = math.max(r, 0.25)
		local part = Instance.new("Part")
		part.Shape = Enum.PartType.Cylinder
		part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch = true, false, false, false
		part.Size = Vector3.new(H / layers + 0.02, r * 2, r * 2)
		part.CFrame = cf * CFrame.new(0, y0 * H + H / layers / 2 - H / 2, 0) * CFrame.Angles(0, 0, math.pi / 2)
		-- shell: soft stripes, lighter towards the top
		local c = a:Lerp(Color3.fromRGB(255, 150, 230), y * 0.6)
		if i % 3 == 1 then
			c = c:Lerp(Color3.new(1, 1, 1), 0.25)
		end
		part.Color = c
		part.Material = Enum.Material.SmoothPlastic
		part.Parent = model
	end
	-- spots: little glowing round bricks stuck on the shell
	local spots = { { 0.3, 0 }, { 0.55, 1.3 }, { 0.45, 2.6 }, { 0.72, 3.9 }, { 0.25, 4.9 }, { 0.62, 5.6 }, { 0.85, 0.7 } }
	for _, sp in ipairs(spots) do
		local y, ang = sp[1], sp[2]
		local t = y * 2 - 1
		local r = R * math.sqrt(math.max(0, 1 - t * t)) * (1 - 0.18 * t)
		local dot = Instance.new("Part")
		dot.Shape = Enum.PartType.Ball
		dot.Anchored, dot.CanCollide, dot.CanQuery, dot.CanTouch = true, false, false, false
		local d = 0.55 + 0.2 * ((ang * 7) % 1)
		dot.Size = Vector3.new(d, d, d)
		dot.CFrame = cf * CFrame.new(math.cos(ang) * (r - 0.12), y * H - H / 2, math.sin(ang) * (r - 0.12))
		dot.Color = b
		dot.Material = Enum.Material.Neon
		dot.Parent = model
	end
	-- a little stud on top
	local top = Instance.new("Part")
	top.Shape = Enum.PartType.Cylinder
	top.Anchored, top.CanCollide, top.CanQuery, top.CanTouch = true, false, false, false
	top.Size = Vector3.new(0.25, 0.6, 0.6)
	top.CFrame = cf * CFrame.new(0, H / 2 + 0.05, 0) * CFrame.Angles(0, 0, math.pi / 2)
	top.Color = b
	top.Material = Enum.Material.Neon
	top.Parent = model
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
