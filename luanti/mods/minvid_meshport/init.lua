local function export_obj()
  local root=minetest.get_worldpath().."/minvid_mesh"; minetest.mkdir(root)
  local obj=io.open(root.."/stage.obj","w"); local mtl=io.open(root.."/stage.mtl","w")
  if not obj or not mtl then return end
  mtl:write("newmtl wood\nKd 0.55 0.32 0.16\nnewmtl grass\nKd 0.26 0.62 0.22\n")
  obj:write("mtllib stage.mtl\n")
  local v=1
  local function cube(x,y,z,mat)
    obj:write("usemtl ",mat,"\n")
    local pts={{x,y,z},{x+1,y,z},{x+1,y+1,z},{x,y+1,z},{x,y,z+1},{x+1,y,z+1},{x+1,y+1,z+1},{x,y+1,z+1}}
    for _,p in ipairs(pts) do obj:write(string.format("v %.3f %.3f %.3f\n",p[1],p[2],p[3])) end
    obj:write(string.format("f %d %d %d %d\n",v,v+1,v+2,v+3)); obj:write(string.format("f %d %d %d %d\n",v+4,v+7,v+6,v+5)); obj:write(string.format("f %d %d %d %d\n",v,v+4,v+5,v+1)); obj:write(string.format("f %d %d %d %d\n",v+3,v+2,v+6,v+7)); obj:write(string.format("f %d %d %d %d\n",v+1,v+5,v+6,v+2)); obj:write(string.format("f %d %d %d %d\n",v,v+3,v+7,v+4)); v=v+8
  end
  for x=-3,2 do for z=-3,2 do cube(x,0,z,"wood") end end
  for x=-3,2 do for y=1,3 do cube(x,y,-4,"wood") end end
  obj:close(); mtl:close(); print("[minvid_meshport] exported "..root.."/stage.obj")
end
minetest.after(1.5, export_obj)
