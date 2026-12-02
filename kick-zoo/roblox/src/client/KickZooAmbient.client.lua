-- Kick Zoo: life around the map (only on your screen): drifting block clouds,
-- birds, butterflies, animals hopping in the rivers, and a mood for every world
-- (falling leaves, snow, embers, sparkles) that follows the camera.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("KickZoo")
local Config = require(Shared:WaitForChild("Config"))
local ModelData = require(Shared:WaitForChild("ModelData"))
local BlockRig = require(Shared:WaitForChild("BlockRig"))

local W, FY, PZ = Config.FIELD_WIDTH, Config.FIELD_Y, Config.PLAZA_Z
local rng = Random.new()
local folder = Instance.new("Folder")
folder.Name = "KickZooAmbient"
folder.Parent = workspace

local function part(size, color, material, transparency)
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Size = size
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.Transparency = transparency or 0
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = folder
	return p
end

------------------------------------------------------------------- clouds
local clouds = {}
for i = 1, 16 do
	local m = Instance.new("Model")
	m.Name = "Cloud"
	local base = part(Vector3.new(30, 8, 18), Color3.new(1, 1, 1))
	base.Parent = m
	local puffs = {}
	for k = 1, rng:NextInteger(2, 4) do
		local p = part(Vector3.new(rng:NextInteger(10, 18), rng:NextInteger(6, 10), rng:NextInteger(10, 16)), Color3.fromRGB(255, 245, 250))
		p.Parent = m
		puffs[k] = { p = p, off = Vector3.new(rng:NextNumber() * 20 - 10, 5, rng:NextNumber() * 8 - 4) }
	end
	m.Parent = folder
	local scale = 0.8 + rng:NextNumber() * 1.2
	clouds[i] = {
		base = base, puffs = puffs, scale = scale,
		pos = Vector3.new(rng:NextNumber() * 900 - 450, 110 + rng:NextNumber() * 60, PZ + 150 - rng:NextNumber() * 1400),
		speed = 3 + rng:NextNumber() * 4,
	}
	base.Size = base.Size * scale
	for _, pf in ipairs(puffs) do
		pf.p.Size = pf.p.Size * scale
		pf.off = pf.off * scale
	end
end

-------------------------------------------------------------------- birds
local birds = {}
local function bird(color)
	local body = part(Vector3.new(0.9, 0.7, 2), color)
	local head = part(Vector3.new(0.7, 0.7, 0.7), color:Lerp(Color3.new(1, 1, 1), 0.2))
	local beak = part(Vector3.new(0.3, 0.3, 0.5), Color3.fromRGB(255, 170, 40))
	local wl = part(Vector3.new(2.4, 0.15, 1.1), color:Lerp(Color3.new(0, 0, 0), 0.15))
	local wr = part(Vector3.new(2.4, 0.15, 1.1), color:Lerp(Color3.new(0, 0, 0), 0.15))
	return { body = body, head = head, beak = beak, wl = wl, wr = wr }
end
for f = 1, 5 do
	local center = Vector3.new(rng:NextNumber() * 300 - 150, 60 + rng:NextNumber() * 30, PZ - 40 - rng:NextNumber() * 500)
	local color = ({ Color3.fromRGB(255, 255, 255), Color3.fromRGB(80, 160, 255), Color3.fromRGB(255, 120, 80), Color3.fromRGB(60, 60, 70) })[rng:NextInteger(1, 4)]
	for k = 1, rng:NextInteger(3, 5) do
		table.insert(birds, { b = bird(color), center = center, r = 50 + rng:NextNumber() * 40, t = rng:NextNumber() * 10, speed = 0.18 + rng:NextNumber() * 0.06, lag = k * 0.06, h = k * 1.5, flap = rng:NextNumber() * 6 })
	end
end

---------------------------------------------------------------- butterflies
local flies = {}
local FLY_COLORS = { Color3.fromRGB(255, 120, 200), Color3.fromRGB(255, 220, 60), Color3.fromRGB(120, 200, 255), Color3.fromRGB(255, 150, 60), Color3.fromRGB(190, 130, 255) }
for i = 1, 24 do
	local c = FLY_COLORS[rng:NextInteger(1, #FLY_COLORS)]
	local home
	repeat
		home = Vector3.new(rng:NextNumber() * (W + 160) - (W / 2 + 80), 3, 4 + rng:NextNumber() * (PZ + 26))
	until not (math.abs(home.X) < W / 2 and home.Z < 66)
	flies[i] = {
		body = part(Vector3.new(0.15, 0.15, 0.6), Color3.fromRGB(40, 30, 30)),
		wl = part(Vector3.new(0.9, 0.05, 0.8), c, Enum.Material.Neon, 0.1),
		wr = part(Vector3.new(0.9, 0.05, 0.8), c, Enum.Material.Neon, 0.1),
		home = home, t = rng:NextNumber() * 20, speed = 0.6 + rng:NextNumber() * 0.6,
	}
end

----------------------------------------------------- animals hopping in rivers
local hoppers = {}
local HOP_ANIMALS = { "turtle", "penguin", "shark", "turtle", "penguin" }
for zi = 2, math.min(#Config.ZONES, 6) do
	local g0, g1 = Config.ZONES[zi - 1].to, Config.ZONES[zi].from
	for k = 1, 2 do
		local id = HOP_ANIMALS[(zi + k) % #HOP_ANIMALS + 1]
		local data = ModelData.animals[id]
		if data then
			local m = BlockRig.buildStatic(data, CFrame.new(), folder, "Hopper", { scale = 0.7 })
			for _, p in ipairs(m:GetDescendants()) do
				if p:IsA("BasePart") then
					p.CanCollide, p.CanQuery, p.CanTouch, p.Anchored = false, false, false, true
				end
			end
			local x = (k == 1 and -1 or 1) * (40 + rng:NextNumber() * 120)
			table.insert(hoppers, { m = m, x = x, z = -(g0 + g1) / 2, t = rng:NextNumber() * 4, period = 2.6 + rng:NextNumber() * 1.6, dir = rng:NextNumber() < 0.5 and -1 or 1, splashed = false })
		end
	end
end
local function splash(pos)
	for i = 1, 6 do
		local d = part(Vector3.new(0.6, 0.6, 0.6), Color3.fromRGB(200, 235, 255), Enum.Material.SmoothPlastic, 0.2)
		d.Position = pos
		local a = i / 6 * math.pi * 2
		TweenService:Create(d, TweenInfo.new(0.6, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = pos + Vector3.new(math.cos(a) * 3, 2.5, math.sin(a) * 3), Transparency = 1 }):Play()
		task.delay(0.65, function()
			d:Destroy()
		end)
	end
end

------------------------------------------------------- a mood for every world
local MOODS = {
	meadow = { tint = Color3.fromRGB(245, 255, 240), fx = { color = Color3.fromRGB(110, 200, 70), size = 0.5, rate = 6, speed = -2, rot = true } },   -- falling leaves
	desert = { tint = Color3.fromRGB(255, 245, 225) },
	snow = { tint = Color3.fromRGB(235, 245, 255), fx = { color = Color3.new(1, 1, 1), size = 0.35, rate = 40, speed = -5 } },                         -- snowflakes
	lava = { tint = Color3.fromRGB(255, 225, 200), fx = { color = Color3.fromRGB(255, 140, 30), size = 0.3, rate = 30, speed = 6, light = true } },    -- embers rising
	cosmic = { tint = Color3.fromRGB(240, 230, 255), fx = { color = Color3.fromRGB(220, 190, 255), size = 0.3, rate = 18, speed = 1, light = true } },
	crystal = { tint = Color3.fromRGB(230, 250, 255), fx = { color = Color3.fromRGB(120, 245, 255), size = 0.3, rate = 16, speed = 1, light = true } },
	thunder = { tint = Color3.fromRGB(230, 235, 255), fx = { color = Color3.fromRGB(190, 200, 230), size = 0.25, rate = 50, speed = -30 } },            -- rain
	ocean = { tint = Color3.fromRGB(235, 250, 255), fx = { color = Color3.fromRGB(220, 245, 255), size = 0.4, rate = 10, speed = 2 } },                 -- bubbles
	sun = { tint = Color3.fromRGB(255, 240, 210), fx = { color = Color3.fromRGB(255, 220, 100), size = 0.3, rate = 14, speed = 1.5, light = true } },
	void = { tint = Color3.fromRGB(235, 220, 255), fx = { color = Color3.fromRGB(190, 80, 255), size = 0.35, rate = 22, speed = 2, light = true } },
}
local tint = Instance.new("ColorCorrectionEffect")
tint.Name = "KickZooWorldTint"
tint.Parent = Lighting
local moodBox = part(Vector3.new(120, 1, 120), Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, 1)
moodBox.Name = "MoodEmitter"
local emitter = Instance.new("ParticleEmitter")
emitter.Texture = "rbxasset://textures/particles/sparkles_main.dds"
emitter.Lifetime = NumberRange.new(4, 7)
emitter.EmissionDirection = Enum.NormalId.Bottom
emitter.SpreadAngle = Vector2.new(25, 25)
emitter.Rate = 0
emitter.Parent = moodBox
local mood = nil
local moodUp = false
local function setMood(id, onField)
	local m = onField and MOODS[id] or nil
	local key = m and id or "lobby"
	if key == mood then
		return
	end
	mood = key
	TweenService:Create(tint, TweenInfo.new(1.5), { TintColor = m and m.tint or Color3.new(1, 1, 1) }):Play()
	local fx = m and m.fx
	emitter.Enabled = fx ~= nil
	moodUp = fx ~= nil and fx.speed > 0
	if fx then
		emitter.Color = ColorSequence.new(fx.color)
		emitter.Size = NumberSequence.new(fx.size)
		emitter.Rate = fx.rate
		emitter.Speed = NumberRange.new(math.abs(fx.speed) * 0.7, math.abs(fx.speed) * 1.3)
		emitter.EmissionDirection = fx.speed < 0 and Enum.NormalId.Bottom or Enum.NormalId.Top
		emitter.LightEmission = fx.light and 1 or 0
		emitter.Rotation = NumberRange.new(0, 360)
		emitter.RotSpeed = fx.rot and NumberRange.new(-90, 90) or NumberRange.new(0)
	end
end
setMood(nil, false)

------------------------------------------------------------------ animate
local T = 0
RunService.RenderStepped:Connect(function(dt)
	T = T + dt
	local cam = workspace.CurrentCamera
	local camPos = cam and cam.CFrame.Position or Vector3.new()

	for _, c in ipairs(clouds) do
		c.pos = c.pos + Vector3.new(c.speed * dt, 0, 0)
		if c.pos.X > 520 then
			c.pos = Vector3.new(-520, c.pos.Y, c.pos.Z)
		end
		c.base.CFrame = CFrame.new(c.pos)
		for _, pf in ipairs(c.puffs) do
			pf.p.CFrame = CFrame.new(c.pos + pf.off)
		end
	end

	for _, b in ipairs(birds) do
		local a = (T - b.lag * 10) * b.speed + b.t
		local p = b.center + Vector3.new(math.cos(a) * b.r, math.sin(a * 2) * 4 + b.h, math.sin(a) * b.r)
		local ahead = b.center + Vector3.new(math.cos(a + 0.05) * b.r, math.sin((a + 0.05) * 2) * 4 + b.h, math.sin(a + 0.05) * b.r)
		local cf = CFrame.lookAt(p, ahead)
		local flap = math.sin(T * 9 + b.flap) * 0.6
		b.b.body.CFrame = cf
		b.b.head.CFrame = cf * CFrame.new(0, 0.3, -1.2)
		b.b.beak.CFrame = cf * CFrame.new(0, 0.25, -1.75)
		b.b.wl.CFrame = cf * CFrame.new(-0.45, 0.1, 0) * CFrame.Angles(0, 0, flap) * CFrame.new(-1.2, 0, 0)
		b.b.wr.CFrame = cf * CFrame.new(0.45, 0.1, 0) * CFrame.Angles(0, 0, -flap) * CFrame.new(1.2, 0, 0)
	end

	for _, f in ipairs(flies) do
		local t = T * f.speed + f.t
		local p = f.home + Vector3.new(math.sin(t * 0.7) * 6 + math.sin(t * 1.9) * 2, 2 + math.sin(t * 1.3) * 1.5 + math.abs(math.sin(t * 3)) * 0.8, math.cos(t * 0.5) * 6)
		local ahead = f.home + Vector3.new(math.sin((t + 0.05) * 0.7) * 6 + math.sin((t + 0.05) * 1.9) * 2, p.Y - f.home.Y, math.cos((t + 0.05) * 0.5) * 6)
		local cf = CFrame.lookAt(p, Vector3.new(ahead.X, p.Y, ahead.Z) + Vector3.new(0.001, 0, 0))
		local flap = math.sin(T * 22 + f.t) * 1.1
		f.body.CFrame = cf
		f.wl.CFrame = cf * CFrame.Angles(0, 0, flap) * CFrame.new(-0.5, 0, 0)
		f.wr.CFrame = cf * CFrame.Angles(0, 0, -flap) * CFrame.new(0.5, 0, 0)
	end

	for _, h in ipairs(hoppers) do
		local t = ((T + h.t) % h.period) / h.period
		local water = FY - 1.4
		local jumpT = math.clamp(t / 0.45, 0, 1) -- jump during the first 45%, then swim under
		local y = water - 2.5 + math.sin(jumpT * math.pi) * 7
		local x = h.x + h.dir * (jumpT * 10)
		if t > 0.45 then
			y = water - 4
			x = h.x + h.dir * 10 - h.dir * ((t - 0.45) / 0.55) * 10
		end
		h.m:PivotTo(CFrame.new(x, y, h.z) * CFrame.Angles(0, h.dir > 0 and -math.pi / 2 or math.pi / 2, 0) * CFrame.Angles(-math.cos(jumpT * math.pi) * 0.6, 0, 0))
		if t > 0.43 and t < 0.47 and not h.splashed then
			h.splashed = true
			if (camPos - Vector3.new(x, y, h.z)).Magnitude < 250 then
				splash(Vector3.new(x, water, h.z))
			end
		elseif t > 0.5 then
			h.splashed = false
		end
	end

	-- world mood follows the camera
	local onField = camPos.Z < -2
	local z = Config.zoneAt(math.max(0, -camPos.Z))
	setMood(z and z.id, onField)
	moodBox.CFrame = CFrame.new(camPos + Vector3.new(0, moodUp and -18 or 25, 0))
end)
