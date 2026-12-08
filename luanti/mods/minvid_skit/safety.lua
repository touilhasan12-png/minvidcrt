local M = {}
local radii = {villager=.65,chicken=.35,human=.55,tnt=.55}
function M.radius(kind) return radii[kind] or .5 end
function M.assert_safe(actors)
  for i=1,#actors do for j=i+1,#actors do
    local a,b=actors[i],actors[j]
    local dx=(a.pos[1]-b.pos[1]); local dz=(a.pos[3]-b.pos[3])
    local d=math.sqrt(dx*dx+dz*dz)
    if d < M.radius(a.type)+M.radius(b.type)+.16 then error("actor overlap: "..a.id.." / "..b.id) end
  end end
end
return M
