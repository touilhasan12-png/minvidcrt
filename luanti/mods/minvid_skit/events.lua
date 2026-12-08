local M = {}
function M.apply(event, actors, state)
  if event.type == "tnt_explosion" and not state.exploded then
    state.exploded = true
    local pos = (actors.tnt and actors.tnt:get_pos()) or {x=0,y=1,z=0}
    minetest.add_particlespawner({amount=48,time=.35,minpos=pos,maxpos={x=pos.x,y=pos.y+1,z=pos.z},minvel={x=-2,y=1,z=-2},maxvel={x=2,y=4,z=2},minexptime=.4,maxexptime=1.0,minsize=2,maxsize=5,texture="minvid_pixel.png^[colorize:#555555:190"})
  elseif event.type == "chicken_fall_on_head" then
    local c=actors.chicken or actors["sidekick"] or actors["chicken"]
    local v=actors.villager or actors.hero or actors["villager"]
    if c and v then local p=v:get_pos(); c:set_pos({x=p.x,y=p.y+1.45,z=p.z}) end
  end
end
return M
