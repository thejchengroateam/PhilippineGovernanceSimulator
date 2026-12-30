"""Engine-backed district map: household/business clusters and facility groups."""
import pygame
from .painter import HudPainter

LABELS={"power_plant":("Power","bolt"),"water_plant":("Water","water_drop"),"government_office":("Public offices","account_balance"),"police_station":("Police","shield"),"health_center":("Clinics","health"),"hospital":("Hospital","health_services"),"grocery":("Groceries","food"),"palengke":("Palengke","food"),"farm":("Farms","eco"),"telecom_hub":("Telecom","telecom"),"waste_center":("Waste","trash"),"wastewater_plant":("Wastewater","water"),"school":("Schools","menu_book")}

def district_rects(size):
    width,height=size
    cell_width=(width-56)/3
    cell_height=(height-140)/2
    return tuple(pygame.Rect(round(24+(i%3)*cell_width),round(88+(i//3)*cell_height),round(cell_width-10),round(cell_height-10)) for i in range(6))

def build_simulation_map(city,size,scale,typography,palette):
    surface=pygame.Surface((round(size[0]*scale),round(size[1]*scale)),pygame.SRCALPHA)
    surface.fill(palette.map_land)
    p=HudPainter(surface,scale,typography,palette)
    for district,rect in enumerate(district_rects(size)):
        p.panel(rect,fill=palette.map_district_a if district%2 else palette.map_district_c,border=palette.map_road,radius=8)
        p.text(city.districts[district],11,palette.map_label,(rect.x+10,rect.y+9),bold=True)
        for i in range(14):
            x=rect.x+8+(i%7)*(rect.width-16)//7
            y=rect.bottom-32+(i//7)*13
            p.panel(pygame.Rect(x,y,max(5,(rect.width-28)//7),8),fill=palette.map_park_bright if i<10 else palette.gold,radius=2)
        groups=[f for f in city.facilities if f.district==district]
        for index,f in enumerate(groups):
            label,icon=LABELS[f.kind]
            y=rect.y+36+index*22
            p.icon(icon,14,palette.map_accent,(rect.x+16,y+6),"center")
            p.text(p.ellipsize(f"{label} x{f.count}",10,rect.width-40),10,palette.map_label,(rect.x+30,y))
    return surface
