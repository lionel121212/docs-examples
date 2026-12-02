-- Kick Zoo: plays the avatar clips made in Blender (AnimData.avatar) on any R15
-- character by writing Motor6D.Transform after Roblox's own animations each frame.
-- No animation upload is needed, so it works in every place the game is published to.
local RunService = game:GetService("RunService")
local AnimData = require(script.Parent.AnimData)
local BlockRig = require(script.Parent.BlockRig)

local AvatarAnim = {}

local FADE_IN = 0.06
local FADE_OUT = 0.15
local cache = {}

local function frames(clipName, joint)
	local key = clipName .. "/" .. joint
	if not cache[key] then
		local list = {}
		for i, s in ipairs(AnimData.avatar[clipName].j[joint]) do
			list[i] = BlockRig.toCF(s)
		end
		cache[key] = list
	end
	return cache[key]
end

local playing = setmetatable({}, { __mode = "k" })

-- Returns true if the clip started (needs an R15 character). opts.loop keeps it running until stop().
function AvatarAnim.play(character, clipName, opts)
	local loop = opts and opts.loop
	local clip = AnimData.avatar[clipName]
	if not clip or not character or not character:FindFirstChild("LowerTorso") then
		return false
	end
	local motors = {}
	for joint in pairs(clip.j) do
		-- classic rigs use Motor6D joints; the newer avatar joints are AnimationConstraints.
		-- Both have a Transform that animations write to.
		for _, m in ipairs(character:GetDescendants()) do
			if m.Name == joint and (m:IsA("Motor6D") or m:IsA("AnimationConstraint")) then
				motors[joint] = m
				break
			end
		end
	end
	if playing[character] then
		playing[character]:Disconnect()
	end
	local t = 0
	local conn
	conn = RunService.Stepped:Connect(function(_, dt)
		t = t + dt
		if loop and t >= clip.len then
			t = t % clip.len
		end
		if (not loop and t >= clip.len) or not character.Parent then
			conn:Disconnect()
			if playing[character] == conn then
				playing[character] = nil
			end
			return
		end
		local w = loop and 1 or math.min(1, t / FADE_IN, (clip.len - t) / FADE_OUT)
		local f = t * clip.fps
		local i = math.floor(f)
		local a = f - i
		for joint, motor in pairs(motors) do
			local list = frames(clipName, joint)
			local n = #list
			local target = list[math.clamp(i + 1, 1, n)]:Lerp(list[math.clamp(i + 2, 1, n)], a)
			motor.Transform = motor.Transform:Lerp(target, w)
		end
	end)
	playing[character] = conn
	return true
end

function AvatarAnim.stop(character)
	if playing[character] then
		playing[character]:Disconnect()
		playing[character] = nil
	end
end

-- Ball spin from Blender, as a rotation for time t (seconds)
local spin
function AvatarAnim.ballSpin(t)
	if not spin then
		spin = {}
		for i, s in ipairs(AnimData.ballSpin.k) do
			spin[i] = BlockRig.toCF(s)
		end
	end
	local clip = AnimData.ballSpin
	local f = (t % clip.len) * clip.fps
	local i = math.floor(f)
	local n = #spin
	return spin[math.clamp(i + 1, 1, n)]:Lerp(spin[math.clamp(i + 2, 1, n)], f - i)
end

AvatarAnim.KICK_CONTACT = AnimData.kickContact
AvatarAnim.POWER_CONTACT = AnimData.powerKickContact or 0.8
-- seconds from the start of each kick clip to the moment the foot hits the ball
function AvatarAnim.contact(style)
	return (AnimData.contacts and AnimData.contacts[style]) or AnimData.kickContact
end

return AvatarAnim
