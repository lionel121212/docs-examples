-- Kick Zoo: plays the movie-style reveals made in Blender (blender/cinematics.py,
-- exported into CineData). A cinematic moves the camera along its Blender camera
-- path, animates its block set pieces, places the caught animal on its track and
-- fires timed events: the sky goes dark, the ground shakes, lightning, dust...
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = script.Parent
local BlockRig = require(Shared.BlockRig)
local CineData = require(Shared.CineData)
local ModelData = require(Shared.ModelData)

local Cinematic = {}
Cinematic.camera = nil   -- the camera CFrame the client should use while one plays

-- which cinematic each animal gets
local BY_ANIMAL = {}
for name, c in pairs(CineData) do
	for _, id in ipairs(c.animals or {}) do
		BY_ANIMAL[id] = name
	end
end

local Config = require(Shared.Config)
for _, a in ipairs(Config.ANIMALS) do
	if a.cine and not BY_ANIMAL[a.id] and CineData[a.cine] then
		BY_ANIMAL[a.id] = a.cine
	end
end

function Cinematic.forAnimal(id, giant)
	return BY_ANIMAL[id] or (giant and "giant") or nil
end

local function toCF(t)
	return CFrame.new(t[1], t[2], t[3], t[4], t[5], t[6], t[7])
end

local function sampleTrack(list, fps, time)
	local f = time * fps
	local i = math.floor(f)
	local a = f - i
	local n = #list
	local c1 = toCF(list[math.clamp(i + 1, 1, n)])
	local c2 = toCF(list[math.clamp(i + 2, 1, n)])
	return c1:Lerp(c2, a)
end

local function part(props, parent)
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	for k, v in pairs(props) do
		p[k] = v
	end
	p.Parent = parent
	return p
end

local function emitter(parent, props)
	local e = Instance.new("ParticleEmitter")
	for k, v in pairs(props) do
		e[k] = v
	end
	e.Parent = parent
	return e
end

------------------------------------------------------------------ the sky
local saved = nil
local cc = nil
local function skyEvent(a)
	if not cc then
		cc = Instance.new("ColorCorrectionEffect")
		cc.Name = "KickZooCinematic"
		cc.Parent = Lighting
	end
	if a.reset then
		if saved then
			TweenService:Create(Lighting, TweenInfo.new(1.2), { ClockTime = saved.clock, Brightness = saved.bright }):Play()
			saved = nil
		end
		TweenService:Create(cc, TweenInfo.new(1.2), { TintColor = Color3.new(1, 1, 1), Brightness = 0, Contrast = 0 }):Play()
		return
	end
	if not saved then
		saved = { clock = Lighting.ClockTime, bright = Lighting.Brightness }
	end
	local tint = a.tint and Color3.fromRGB(a.tint[1], a.tint[2], a.tint[3]) or Color3.new(1, 1, 1)
	TweenService:Create(Lighting, TweenInfo.new(1.0, Enum.EasingStyle.Sine), { ClockTime = a.clock or Lighting.ClockTime, Brightness = 1.6 }):Play()
	TweenService:Create(cc, TweenInfo.new(1.0, Enum.EasingStyle.Sine), { TintColor = tint, Brightness = a.bright or 0, Contrast = 0.15 }):Play()
end

-- put the sky back (also used if a cinematic is cut short)
function Cinematic.resetSky()
	skyEvent({ reset = true })
end

------------------------------------------------------------ the title card
-- a movie-style title: a thin line, the tier, then the animal's name
local titleGui
local function showTitle(tier, name, color)
	local pg = Players.LocalPlayer and Players.LocalPlayer:FindFirstChild("PlayerGui")
	if not pg then
		return
	end
	if titleGui then
		titleGui:Destroy()
	end
	titleGui = Instance.new("ScreenGui")
	titleGui.Name = "KickZooCineTitle"
	titleGui.IgnoreGuiInset = true
	titleGui.DisplayOrder = 50
	titleGui.Parent = pg
	local function lbl(text, font, y, h, col)
		local l = Instance.new("TextLabel")
		l.BackgroundTransparency = 1
		l.AnchorPoint = Vector2.new(0.5, 0.5)
		l.Position = UDim2.fromScale(0.5, y)
		l.Size = UDim2.new(0.9, 0, h, 0)
		l.Font = font
		l.TextScaled = true
		l.Text = text
		l.TextColor3 = col
		l.TextTransparency = 1
		l.Parent = titleGui
		local st = Instance.new("UIStroke")
		st.Thickness = 4
		st.Color = Color3.fromRGB(10, 10, 16)
		st.Transparency = 1
		st.Parent = l
		return l, st
	end
	local line = Instance.new("Frame")
	line.AnchorPoint = Vector2.new(0.5, 0.5)
	line.Position = UDim2.fromScale(0.5, 0.735)
	line.Size = UDim2.new(0, 0, 0, 3)
	line.BorderSizePixel = 0
	line.BackgroundColor3 = color
	line.Parent = titleGui
	local top, st1 = lbl(tier, Enum.Font.GothamBold, 0.7, 0.04, color:Lerp(Color3.new(1, 1, 1), 0.4))
	local big, st2 = lbl(name, Enum.Font.LuckiestGuy, 0.8, 0.11, Color3.new(1, 1, 1))
	local grad = Instance.new("UIGradient")
	grad.Rotation = 90
	grad.Color = ColorSequence.new(Color3.new(1, 1, 1), color)
	grad.Parent = big
	big.Size = UDim2.new(1.3, 0, 0.11, 0)
	TweenService:Create(line, TweenInfo.new(0.6, Enum.EasingStyle.Quint), { Size = UDim2.new(0.5, 0, 0, 3) }):Play()
	task.delay(0.2, function()
		TweenService:Create(top, TweenInfo.new(0.5), { TextTransparency = 0 }):Play()
		TweenService:Create(st1, TweenInfo.new(0.5), { Transparency = 0 }):Play()
	end)
	task.delay(0.45, function()
		TweenService:Create(big, TweenInfo.new(0.9, Enum.EasingStyle.Quint), { TextTransparency = 0, Size = UDim2.new(0.9, 0, 0.11, 0) }):Play()
		TweenService:Create(st2, TweenInfo.new(0.9), { Transparency = 0 }):Play()
	end)
	local gui = titleGui
	task.delay(3.2, function()
		for _, o in ipairs(gui:GetDescendants()) do
			if o:IsA("TextLabel") then
				TweenService:Create(o, TweenInfo.new(0.6), { TextTransparency = 1 }):Play()
			elseif o:IsA("UIStroke") then
				TweenService:Create(o, TweenInfo.new(0.6), { Transparency = 1 }):Play()
			elseif o:IsA("Frame") then
				TweenService:Create(o, TweenInfo.new(0.6), { BackgroundTransparency = 1 }):Play()
			end
		end
		task.wait(0.7)
		gui:Destroy()
	end)
end

--------------------------------------------------- movie mode for the screen
-- hide the game buttons and slide in black movie bars
local hiddenGuis = {}
local barsGui
local function movieMode(on)
	local pg = Players.LocalPlayer and Players.LocalPlayer:FindFirstChild("PlayerGui")
	if not pg then
		return
	end
	if on then
		for _, g in ipairs(pg:GetChildren()) do
			if g:IsA("ScreenGui") and g.Enabled and g.Name ~= "KickZooCineTitle" and g.Name ~= "KickZooCineBars" then
				g.Enabled = false
				table.insert(hiddenGuis, g)
			end
		end
		if not barsGui then
			barsGui = Instance.new("ScreenGui")
			barsGui.Name = "KickZooCineBars"
			barsGui.IgnoreGuiInset = true
			barsGui.DisplayOrder = 40
			for _, top in ipairs({ true, false }) do
				local b = Instance.new("Frame")
				b.Name = top and "Top" or "Bottom"
				b.BorderSizePixel = 0
				b.BackgroundColor3 = Color3.new(0, 0, 0)
				b.Size = UDim2.fromScale(1, 0.12)
				b.Position = UDim2.fromScale(0, top and -0.12 or 1)
				b.Parent = barsGui
			end
		end
		barsGui.Parent = pg
		TweenService:Create(barsGui.Top, TweenInfo.new(0.5, Enum.EasingStyle.Quad), { Position = UDim2.fromScale(0, 0) }):Play()
		TweenService:Create(barsGui.Bottom, TweenInfo.new(0.5, Enum.EasingStyle.Quad), { Position = UDim2.fromScale(0, 0.88) }):Play()
	else
		for _, g in ipairs(hiddenGuis) do
			if g.Parent then
				g.Enabled = true
			end
		end
		table.clear(hiddenGuis)
		if barsGui then
			barsGui.Top.Position = UDim2.fromScale(0, -0.12)
			barsGui.Bottom.Position = UDim2.fromScale(0, 1)
			barsGui.Parent = nil
		end
	end
end

----------------------------------------------------------------- the show
-- opts: animal (id), scale (number), animalScale, parent (Instance), tier, title, color,
-- hooks = { flash(Color3) }
-- returns how long it lasts
function Cinematic.play(name, origin, opts)
	local data = CineData[name]
	if not data then
		return 0
	end
	local s = opts.scale or 1
	local hooks = opts.hooks or {}
	movieMode(true)
	local folder = Instance.new("Folder")
	folder.Name = "Cinematic_" .. name
	folder.Parent = opts.parent or workspace
	local set = BlockRig.new(data, folder, "Set", { scale = s })
	set:setCFrame(origin)
	set:play("Play", { loop = false, fade = 0 })
	local animal
	if opts.animal and ModelData.animals[opts.animal] then
		animal = BlockRig.new(ModelData.animals[opts.animal], folder, opts.animal, { scale = opts.animalScale or s })
		animal:play("Idle")
	end
	local function at(x, z, y)
		return origin * Vector3.new((x or 0) * s, (y or 0) * s, (z or 0) * s)
	end

	local handlers = {}
	function handlers.sky(a)
		skyEvent(a)
	end
	local shakeAmp, shakeEnd = 0, 0
	function handlers.shake(a)
		local now = os.clock()
		shakeAmp = math.max(now < shakeEnd and shakeAmp or 0, (a.amount or 1) * 1.2 * s)
		shakeEnd = math.max(shakeEnd, now + (a.time or 0.5))
	end
	handlers.clank = function()
		handlers.shake({ amount = 0.25, time = 0.15 })
	end
	handlers.thud = function()
		handlers.shake({ amount = 0.4, time = 0.25 })
	end
	function handlers.flash(a)
		if hooks.flash then
			local c = a.color or { 255, 255, 255 }
			hooks.flash(Color3.fromRGB(c[1], c[2], c[3]))
		end
	end
	function handlers.title()
		if animal then
			animal:play("Happy", { loop = false })
			task.delay(1.1, function()
				if animal.model.Parent then
					animal:play("Idle")
				end
			end)
		end
		if opts.title then
			showTitle(opts.tier or "", opts.title, opts.color or Color3.fromRGB(255, 205, 40))
		end
	end
	function handlers.boom(a)
		local e = Instance.new("Explosion")
		e.Position = at(a.x, a.z)
		e.BlastPressure = 0
		e.BlastRadius = (a.size or 6) * s
		e.DestroyJointRadiusPercent = 0
		e.ExplosionType = Enum.ExplosionType.NoCraters
		e.Parent = workspace
	end
	function handlers.rain(a)
		if a.on then
			local cloud = part({ Transparency = 1, Size = Vector3.new(90, 1, 90) * s, CFrame = CFrame.new(at(0, 0, 45)) }, folder)
			cloud.Name = "Rain"
			emitter(cloud, { Texture = "rbxasset://textures/particles/sparkles_main.dds", Color = ColorSequence.new(Color3.fromRGB(180, 200, 255)), Rate = 400, Lifetime = NumberRange.new(1.2, 1.6), Speed = NumberRange.new(60, 70), EmissionDirection = Enum.NormalId.Bottom, SpreadAngle = Vector2.new(4, 4), Size = NumberSequence.new(0.25), Transparency = NumberSequence.new(0.3) })
		else
			local r = folder:FindFirstChild("Rain")
			if r then
				r:Destroy()
			end
		end
	end
	function handlers.dust(a)
		local n = 16
		for i = 1, n do
			local ang = i / n * math.pi * 2
			local p0 = at(math.cos(ang) * 2, math.sin(ang) * 2, 0.5)
			local bit = part({ Size = Vector3.new(2, 2, 2) * s, Color = Color3.fromRGB(190, 160, 120), Material = Enum.Material.SmoothPlastic, CFrame = CFrame.new(p0) }, folder)
			local p1 = at(math.cos(ang) * (a.size or 12), math.sin(ang) * (a.size or 12), 2)
			TweenService:Create(bit, TweenInfo.new(0.9, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { CFrame = CFrame.new(p1) * CFrame.Angles(2, 1, 0), Transparency = 1, Size = Vector3.new(5, 5, 5) * s }):Play()
		end
	end
	function handlers.splash(a)
		for i = 1, 12 do
			local ang = i / 12 * math.pi * 2
			local p0 = at(math.cos(ang) * 4, math.sin(ang) * 4, 0)
			local w = part({ Size = Vector3.new(2, 2, 2) * s, Color = Color3.fromRGB(90, 180, 255), Material = Enum.Material.Glass, Transparency = 0.2, CFrame = CFrame.new(p0) }, folder)
			TweenService:Create(w, TweenInfo.new(0.8, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { CFrame = CFrame.new(p0 + Vector3.new(0, (a.size or 12) * s, 0)), Transparency = 1 }):Play()
		end
	end
	function handlers.firepillar(a)
		local p = part({ Transparency = 1, Size = Vector3.new(8, 1, 8) * s, CFrame = CFrame.new(at(0, 0, 0)) }, folder)
		emitter(p, { Texture = "rbxasset://textures/particles/fire_main.dds", Color = ColorSequence.new(Color3.fromRGB(255, 240, 120), Color3.fromRGB(255, 70, 20)), LightEmission = 1, Rate = 140, Lifetime = NumberRange.new(1.4, 2), Speed = NumberRange.new(30, 45), SpreadAngle = Vector2.new(10, 10), Size = NumberSequence.new(6 * s, 1) })
		local l = Instance.new("PointLight")
		l.Color = Color3.fromRGB(255, 130, 40)
		l.Range = 60
		l.Brightness = 8
		l.Parent = p
		task.delay(2.4, function()
			p:Destroy()
		end)
	end
	function handlers.sparkle(a)
		local p = part({ Transparency = 1, Size = Vector3.new(10, 10, 10) * s, CFrame = CFrame.new(at(0, 0, 2)) }, folder)
		emitter(p, { Texture = "rbxasset://textures/particles/sparkles_main.dds", Color = ColorSequence.new(Color3.fromRGB(255, 240, 200), Color3.fromRGB(255, 140, 240)), LightEmission = 1, Rate = 120, Lifetime = NumberRange.new(1, 2), Speed = NumberRange.new(6, 14), SpreadAngle = Vector2.new(180, 180), Size = NumberSequence.new(1) })
		task.delay(1.5, function()
			p:Destroy()
		end)
	end
	function handlers.pulse(a)
		local c = a.color or { 255, 150, 50 }
		local p = part({ Transparency = 1, Size = Vector3.new(1, 1, 1), CFrame = CFrame.new(at(0, 0, 5)) }, folder)
		local l = Instance.new("PointLight")
		l.Color = Color3.fromRGB(c[1], c[2], c[3])
		l.Range = 40
		l.Brightness = 0
		l.Parent = p
		TweenService:Create(l, TweenInfo.new(0.35, Enum.EasingStyle.Sine, Enum.EasingDirection.Out, 0, true), { Brightness = 10 }):Play()
		handlers.shake({ amount = 0.2, time = 0.2 })
		task.delay(0.8, function()
			p:Destroy()
		end)
	end
	function handlers.alarm(a)
		task.spawn(function()
			for _ = 1, a.times or 4 do
				if not cc then
					return
				end
				TweenService:Create(cc, TweenInfo.new(0.2), { TintColor = Color3.fromRGB(255, 110, 110) }):Play()
				task.wait(0.3)
				TweenService:Create(cc, TweenInfo.new(0.2), { TintColor = Color3.fromRGB(255, 200, 200) }):Play()
				task.wait(0.3)
			end
		end)
	end

	local events = table.clone(data.events)
	table.sort(events, function(x, y)
		return x.t < y.t
	end)
	local nextEvent = 1
	local fps = data.clips.Play.fps
	local t0 = os.clock()
	local conn
	conn = RunService.RenderStepped:Connect(function()
		local t = os.clock() - t0
		while events[nextEvent] and events[nextEvent].t <= t do
			local e = events[nextEvent]
			nextEvent = nextEvent + 1
			local h = handlers[e.k]
			if h then
				task.spawn(h, e.a or {})
			end
		end
		local tt = math.min(t, data.len)
		local cam = sampleTrack(data.track.cam, fps, tt)
		local look = sampleTrack(data.track.look, fps, tt)
		local camCF = CFrame.lookAt(origin * (cam.Position * s), origin * (look.Position * s))
		local now = os.clock()
		if now < shakeEnd then
			local k = math.min(1, (shakeEnd - now) / 0.3) * shakeAmp
			camCF = camCF * CFrame.new((math.random() - 0.5) * k, (math.random() - 0.5) * k, 0) * CFrame.Angles(0, 0, (math.random() - 0.5) * k * 0.03)
		end
		Cinematic.camera = camCF
		if animal then
			local a = sampleTrack(data.track.animal, fps, tt)
			animal:setCFrame(origin * CFrame.new(a.Position * s) * a.Rotation)
		end
		if t > data.len then
			conn:Disconnect()
		end
	end)
	-- the animal and the set stay until the client says the show is over
	Cinematic.current = { folder = folder, conn = conn, set = set, animal = animal }
	return data.len
end

-- clean up the last cinematic (and put the sky back)
function Cinematic.stop()
	local c = Cinematic.current
	if c then
		c.conn:Disconnect()
		c.set:destroy()
		if c.animal then
			c.animal:destroy()
		end
		c.folder:Destroy()
		Cinematic.current = nil
	end
	Cinematic.camera = nil
	Cinematic.resetSky()
	movieMode(false)
end

return Cinematic
