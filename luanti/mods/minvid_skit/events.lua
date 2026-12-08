local M = {}
function M.apply(event, actors, state, elapsed)
  if event.type == "tnt_explosion" and not state.exploded then
    state.exploded = true
    local pos = (actors.tnt and actors.tnt:get_pos()) or {x=0,y=1,z=0}
    minetest.add_particlespawner({amount=48,time=.35,minpos=pos,maxpos={x=pos.x,y=pos.y+1,z=pos.z},minvel={x=-2,y=1,z=-2},maxvel={x=2,y=4,z=2},minexptime=.4,maxexptime=1.0,minsize=2,maxsize=5,texture="minvid_pixel.png^[colorize:#555555:190"})
  elseif event.type == "chicken_fall_on_head" and not state.chicken_fall then
    local c=actors.chicken or actors["sidekick"]
    local v=actors.villager or actors.hero
    if c and v then
      local p=v:get_pos();state.chicken_fall={start=elapsed or 0,duration=.65,from={x=p.x,y=p.y+4.0,z=p.z},to={x=p.x,y=p.y+1.45,z=p.z}}
      c:set_pos(state.chicken_fall.from)
    end
  end
end
function M.update(elapsed,actors,state)
 local f=state.chicken_fall;if not f then return end
 local u=math.max(0,math.min(1,(elapsed-f.start)/f.duration));local s=u*u*(3-2*u);local c=actors.chicken or actors.sidekick
 if c then c:set_pos({x=f.from.x+(f.to.x-f.from.x)*s,y=f.from.y+(f.to.y-f.from.y)*s,z=f.from.z+(f.to.z-f.from.z)*s}) end
 if u>=1 then state.chicken_fall=nil end
end
return M
