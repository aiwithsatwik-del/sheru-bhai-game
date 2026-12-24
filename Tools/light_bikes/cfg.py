import os;U=os.environ.get("ALEX_MODELS","alex_models").rstrip("/")+"/"     # folder with the owner's originals
B=dict(parts=["Fairing_and_frame","Fork_and_bars","Wheel_front","Wheel_rear"],texel=[1,1,.85,.85],spin=[2,3])
r=lambda f,x,y,X,Y:(f,x/966,y/966,X/966,Y/966)
CFG=dict(
 zx10r=dict(B,override={"glass":dict(c=[.5,.52,.55],r=.05,m=1)},opaque=["glass"],src=U+"bikes/Kawasaki zx10r",file="bike_zx10r",mat="Bike_zx10r",erase=[r(f,*q) for f in("plastic_baseColor","plastic_normal","plastic_metallicRoughness") for q in((292,368,325,398),(290,456,322,484),(355,550,410,625),(150,632,204,708),(730,2,765,16),(730,364,764,380),(824,350,850,416),(896,598,924,664),(570,806,590,860),(642,744,678,786),(733,778,750,808),(814,780,833,806))]),
 h2=dict(B,src=U+"bikes/2020 Kawasaki Ninja H2",file="bike_h2",mat="Bike_h2",glass=(.5,.56,.6,1),glass_alpha=.35,erase=[r("mat_livery_0",2,80,60,180)],override={"mat_livery_0_305_001_COLOR_0":dict(r=.16),"mat_mirrorview_COLOR_0":dict(r=.05),"mat_fronttyre001_COLOR_0":dict(r=.75,m=0),"mat_backtyre001_COLOR_0":dict(r=.75,m=0),"mat_brake305_COLOR_0":dict(r=.28,m=.95),"mat_brake305_COLOR_0.002":dict(r=.28,m=.95)},alpha_always=True),
 cbr=dict(B,src=U+"bikes/Honda CBR650R",file="bike_cbr",mat="Bike_cbr",glass_alpha=.45,override={"tire11":dict(c=[.014,.014,.015],r=.8),"sidewall1":dict(c=[.014,.014,.015],r=.75),"bakablack.003":dict(c=[.012,.012,.013]),"bakablack.004":dict(c=[.012,.012,.013]),"Material.009":dict(m=.8)},alpha_always=True),
 p1=dict(hinge=[-.80,-.72,.70],src=U+"cars/Mclaren P1",file="car_p1",mat="Car_p1",mirror=True,spin=[5],alpha_always=False,min_rough=.14,
  parts=["Body","Door_right","Door_left","Inside","Steering_wheel","Wheel","Caliper_front_left","Caliper_front_right"],texel=[1,1.05,1.05,1,1.7,1.15,1,1],
  sets=dict(out=dict(parts=[0,1,2,5,6,7],size=1,tail=""),ins=dict(parts=[3,4],size=.5,tail="_inside")),
  glass=(.2,.27,.31,1),glass_alpha=.16,opaque=["red_glass.001","logo_caliper.001"],
  override={"red_glass.001":dict(c=[.75,.012,.008],r=.12,m=0),"logo_caliper.001":dict(c=[0,.12,.107],r=.4,m=.3),"tires.001":dict(c=[.014,.014,.015],r=.8,m=0),"mclaren_p1_gtr_wheel.006":dict(c=[.02,.02,.02],r=.4,m=.5),
   "black_matter.001":dict(c=[.02,.02,.021],r=.5,m=0),"black.001":dict(c=[.01,.01,.011],r=.6,m=0),"material_0.001":dict(c=[.85,.87,.9],r=.3,m=0),"pedals.002":dict(c=[.5,.5,.52],r=.4),"speaker.001":dict(c=[.03,.03,.03],m=0),"Material.006":dict(r=.62,m=0),"MI_Leather.001":dict(r=.62,m=0),"Material.010":dict(r=.85,m=0)}),
)
