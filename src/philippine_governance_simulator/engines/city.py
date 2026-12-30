"""District-based city economy and service flows, stepped in whole game minutes.

Household cohorts account for every household/person. Facilities are groups of
real establishments, not one Python object per building. Money uses centavos;
utilities/food use physical inventory units. No player actions or event log.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
import math
import random

MINUTES_PER_DAY = 1440
FACILITY_KINDS = ("power_plant", "water_plant", "government_office", "police_station", "health_center", "hospital", "grocery", "palengke", "farm", "telecom_hub", "waste_center", "wastewater_plant", "school")


def integer(value, low=0, high=10**18):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("Invalid city integer.")

def number(value, low=0, high=1e18):
    if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError("Invalid city quantity.")

@dataclass(frozen=True, slots=True)
class HouseholdGroup:
    district: int
    households: int
    members: int
    workers: int
    daily_wage: float
    cash_per_household: float
    happiness: float

    def __post_init__(self):
        integer(self.district,0,11); integer(self.households,1,1_000_000)
        integer(self.members,1,8); integer(self.workers,0,self.members)
        number(self.daily_wage,0,100_000); number(self.cash_per_household,0,1e12); number(self.happiness,0,100)

@dataclass(frozen=True, slots=True)
class BusinessGroup:
    district: int
    kind: str
    establishments: int
    jobs_each: int
    daily_sales_each: float

    def __post_init__(self):
        integer(self.district,0,11)
        if self.kind not in {"retail","services","industry"}:
            raise ValueError("Unknown business type.")
        integer(self.establishments,1,100_000); integer(self.jobs_each,1,10000); number(self.daily_sales_each,0,1e10)

@dataclass(frozen=True, slots=True)
class FacilityGroup:
    district: int
    kind: str
    count: int
    capacity_per_day: float
    daily_cost_cents: int
    jobs: int
    condition: float = 95.0

    def __post_init__(self):
        integer(self.district,0,11)
        if self.kind not in FACILITY_KINDS:
            raise ValueError("Unknown facility type.")
        integer(self.count,1,100_000); number(self.capacity_per_day)
        integer(self.daily_cost_cents); integer(self.jobs,0,10_000_000); number(self.condition,0,100)

@dataclass(frozen=True, slots=True)
class CityState:
    seed: int
    districts: tuple[str,...]
    households: tuple[HouseholdGroup,...]
    businesses: tuple[BusinessGroup,...]
    facilities: tuple[FacilityGroup,...]
    initial_cash_cents: int
    cash_cents: int
    elapsed_minutes: int = 0
    total_income_cents: int = 0
    total_expense_cents: int = 0
    today_income_cents: int = 0
    today_expense_cents: int = 0
    income_remainder: float = 0.0
    expense_remainder: float = 0.0
    daily_income_cents: int = 0
    daily_expense_cents: int = 0
    energy_kwh: float = 0.0
    water_litres: float = 0.0
    food_servings: float = 0.0
    waste_backlog_kg: float = 0.0
    wastewater_backlog_litres: float = 0.0
    services: tuple[int,...] = (100,)*8
    approval: float = 65.0
    employment: float = 1.0
    business_activity: float = 1.0
    funding: float = 1.0
    migration_remainder: float = 0.0
    last_population_change: int = 0

    def __post_init__(self):
        integer(self.seed,0,2**31-1); integer(self.elapsed_minutes,0,30_000_000)
        if len(self.districts) != 6 or any(not isinstance(n,str) or not n.strip() or len(n)>80 for n in self.districts):
            raise ValueError("Invalid city districts.")
        for collection,limit,model in ((self.households,256,HouseholdGroup),(self.businesses,48,BusinessGroup),(self.facilities,64,FacilityGroup)):
            if not 1 <= len(collection) <= limit or any(not isinstance(item,model) or item.district >= len(self.districts) for item in collection):
                raise ValueError("Invalid city entities.")
        if self.population > 10_000_000:
            raise ValueError("City population exceeds the supported limit.")
        for name in ("initial_cash_cents","cash_cents","total_income_cents","total_expense_cents","today_income_cents","today_expense_cents","daily_income_cents","daily_expense_cents"):
            integer(getattr(self,name))
        if self.cash_cents != self.initial_cash_cents + self.total_income_cents - self.total_expense_cents:
            raise ValueError("City treasury ledger does not balance.")
        if self.today_income_cents > self.total_income_cents or self.today_expense_cents > self.total_expense_cents:
            raise ValueError("Invalid daily treasury totals.")
        for name in ("income_remainder","expense_remainder"):
            number(getattr(self,name),0,0.9999999999999999)
        for name in ("energy_kwh","water_litres","food_servings","waste_backlog_kg","wastewater_backlog_litres"):
            number(getattr(self,name))
        if len(self.services)!=8:
            raise ValueError("Eight city services are required.")
        for value in self.services:
            integer(value,0,100)
        number(self.approval,0,100)
        for name in ("employment","business_activity","funding"):
            number(getattr(self,name),0,1)
        number(self.migration_remainder,-100_000,100_000)
        integer(self.last_population_change,-10_000_000,10_000_000)

    @property
    def population(self):
        return sum(g.households*g.members for g in self.households)

    @property
    def household_count(self):
        return sum(g.households for g in self.households)

    @property
    def worker_count(self):
        return sum(g.households*g.workers for g in self.households)

    def facility_count(self,kind):
        return sum(f.count for f in self.facilities if f.kind==kind)

    def capacity(self,kind):
        return sum(f.capacity_per_day*f.condition/100 for f in self.facilities if f.kind==kind)


def create_city(population: int, treasury_millions: float, *, seed: int=1) -> CityState:
    integer(population,1000,10_000_000); integer(seed,0,2**31-1)
    number(treasury_millions,0,500)
    rng=random.Random(seed)
    districts=("Poblacion", "San Roque", "Mabini", "Riverside", "Bagong Silang", "Maligaya")
    # Exact population, with varied household sizes/incomes in each district.
    groups=[]
    remaining=population
    for district in range(len(districts)):
        people = remaining if district==len(districts)-1 else population//len(districts)
        remaining-=people
        for size,share in ((3,.2),(4,.5),(5,.3)):
            count=min(people//size,max(1,int((population/len(districts))*share/size)))
            if count:
                groups.append(HouseholdGroup(district,count,size,min(2,size),rng.randint(450,950),rng.randint(5000,22000),rng.randint(58,78)))
                people-=count*size
        if people:
            groups.append(HouseholdGroup(district,people,1,1,rng.randint(450,850),8000,65))
    businesses=[]
    for district in range(6):
        for kind,jobs,sales in (("retail",10,18000),("services",18,26000),("industry",55,95000)):
            count=max(1,round(population/6/200*(1 if kind!="industry" else .6)))
            businesses.append(BusinessGroup(district,kind,count,jobs,sales))
    # Capacity is aggregate across the stated number of establishments, per day.
    specs=(
        ("power_plant",2,population*2.8,population*1.6,20),
        ("water_plant",2,population*170,population*1.1,18),
        ("government_office",3,population,population*2.6,35),
        ("police_station",max(1,population//6000),population*.92,population*1.2,24),
        ("health_center",max(2,population//3000),population*.009,population*1.4,14),
        ("hospital",max(1,population//18000),population*.006,population*2.1,65),
        ("grocery",max(3,population//2000),population*1.6,population*.35,12),
        ("palengke",max(1,population//8000),population*2.2,population*.45,25),
        ("farm",max(2,population//1500),population*1.3,population*.5,16),
        ("telecom_hub",max(1,population//6000),population*1.02,population*.45,10),
        ("waste_center",max(1,population//12000),population*.78,population*.65,25),
        ("wastewater_plant",max(1,population//18000),population*125,population*.8,20),
        ("school",max(2,population//3500),population*.32,population*1.5,30),
    )
    facilities=tuple(FacilityGroup(i%6,kind,count,capacity,round(cost*100),jobs*count,rng.randint(88,98)) for i,(kind,count,capacity,cost,jobs) in enumerate(specs))
    cents=round(treasury_millions*100_000_000)
    initial=CityState(seed,districts,tuple(groups),tuple(businesses),facilities,cents,cents,energy_kwh=population*2.2*.25,water_litres=population*120*3,food_servings=population*3*5)
    survey=CityEngine._minute(initial,480)
    return replace(initial,services=survey.services,employment=survey.employment,business_activity=survey.business_activity,daily_income_cents=survey.daily_income_cents,daily_expense_cents=survey.daily_expense_cents)


def city_from_dict(raw) -> CityState:
    if not isinstance(raw,dict):
        raise ValueError("Invalid city payload.")
    data=dict(raw)
    for name,model,limit in (("households",HouseholdGroup,256),("businesses",BusinessGroup,48),("facilities",FacilityGroup,64)):
        entries=data[name]
        if not isinstance(entries,list) or not 1<=len(entries)<=limit:
            raise ValueError("City entity limit exceeded.")
        data[name]=tuple(model(**entry) for entry in entries)
    if not isinstance(data["districts"],list) or not isinstance(data["services"],list):
        raise ValueError("Invalid city collection.")
    data["districts"]=tuple(data["districts"]); data["services"]=tuple(data["services"])
    return CityState(**data)

class CityEngine:
    @staticmethod
    def advance(city: CityState, minutes: int, *, start_minute: int=480) -> CityState:
        integer(minutes,0,1440*366)
        integer(start_minute,0,1439)
        for _ in range(minutes):
            city=CityEngine._minute(city,(start_minute+city.elapsed_minutes+1)%1440)
        return city

    @staticmethod
    def _minute(city,minute_of_day):
        population=city.population
        workers=city.worker_count
        hour=minute_of_day/60
        demand_factor=.9+.2*math.sin((hour-6)/24*math.tau)**2
        # Existing businesses earn income; service failures reduce their output.
        output=.25+.75*city.business_activity
        household_tax=sum(g.households*g.workers*g.daily_wage for g in city.households)*city.employment*.025
        sales_tax=sum(b.establishments*b.daily_sales_each for b in city.businesses)*output*.022
        national_allotment=population*13.5
        daily_income=(household_tax+sales_tax+national_allotment)*100
        # Imported food replenishes locally produced food; it costs the treasury.
        import_cost=population*2.2*2.0*100
        daily_expense=sum(f.daily_cost_cents for f in city.facilities)+import_cost
        incoming=city.income_remainder+daily_income/1440
        income=math.floor(incoming)
        expense_due=city.expense_remainder+daily_expense/1440
        requested=math.floor(expense_due)
        expense=min(requested,city.cash_cents+income)
        funding=expense/requested if requested else 1.0
        treasury=city.cash_cents+income-expense
        capacity=lambda kind: city.capacity(kind)*funding/1440
        def supply(stock,produced,demand,ceiling):
            available=stock+produced
            served=min(available,demand)
            return max(0,min(ceiling,available-served)), served/demand if demand else 1
        energy,energy_ok=supply(city.energy_kwh,capacity('power_plant'),population*2.2*demand_factor/1440,population*2.2*.5)
        water,water_ok=supply(city.water_litres,capacity('water_plant')*(.35+.65*energy_ok),population*120*demand_factor/1440,population*120*4)
        food_produced=capacity('farm')*water_ok + population*2.2*funding/1440
        food,food_stock_ok=supply(city.food_servings,food_produced,population*3/1440,population*3*7)
        food_distribution=(capacity('grocery')+capacity('palengke'))/(population*3/1440)
        food_ok=min(food_stock_ok,food_distribution,1)
        service_load=.9+.2*math.sin(hour/24*math.tau)**2
        health=min(1,(capacity('health_center')+capacity('hospital'))*water_ok*energy_ok/(population*.015*service_load/1440))
        safety=min(1,capacity('police_station')/(population*service_load/1440))
        telecom=min(1,capacity('telecom_hub')*energy_ok/(population*service_load/1440))
        waste_due=city.waste_backlog_kg+population*.75/1440
        waste_removed=min(waste_due,capacity('waste_center'))
        waste=max(0,waste_due-waste_removed)
        waste_ok=max(0,1-waste/(population*.75*2))
        wastewater_due=city.wastewater_backlog_litres+population*96*water_ok/1440
        treated=min(wastewater_due,capacity('wastewater_plant')*energy_ok)
        wastewater=max(0,wastewater_due-treated)
        wastewater_ok=max(0,1-wastewater/(population*96*2))
        services=tuple(round(100*max(0,min(1,v))) for v in (energy_ok,water_ok,telecom,health,food_ok,safety,waste_ok,wastewater_ok))
        activity=max(0,min(1,.3*energy_ok+.2*water_ok+.2*food_ok+.15*telecom+.15*safety))
        jobs=sum(b.establishments*b.jobs_each for b in city.businesses)*activity + sum(f.jobs for f in city.facilities)*funding
        employment=min(1,jobs/max(1,workers))
        target=.75*(sum(services)/8)+.25*employment*100
        approval=max(0,min(100,city.approval+(target-city.approval)*.0015))
        households=[]
        for g in city.households:
            wage=g.workers*g.daily_wage*employment/1440
            essentials=g.members*105/1440
            tax=wage*.025
            cash=max(0,g.cash_per_household+wage-essentials-tax)
            happiness=max(0,min(100,g.happiness+(target-g.happiness)*.0015))
            households.append(replace(g,cash_per_household=cash,happiness=happiness))
        change=city.last_population_change
        migration=city.migration_remainder
        if minute_of_day==0:
            index=next((i for i,g in enumerate(households) if g.members==4),0)
            cohort_size=households[index].members
            migration+=population*((approval-60)/100)*.0008/cohort_size
            count=math.trunc(migration)
            migration-=count
            if count:
                g=households[index]
                count=max(1-g.households,min(count,(10_000_000-population)//cohort_size))
                households[index]=replace(g,households=g.households+count)
                change=count*cohort_size
            else:
                change=0
        # Routine maintenance gradually restores funded facilities; shortages cause wear.
        facilities=tuple(replace(f,condition=max(20,min(100,f.condition+(funding-.85)*.08/1440))) for f in city.facilities)
        return replace(city,households=tuple(households),facilities=facilities,
            elapsed_minutes=city.elapsed_minutes+1,cash_cents=treasury,
            total_income_cents=city.total_income_cents+income,total_expense_cents=city.total_expense_cents+expense,
            today_income_cents=(0 if minute_of_day==0 else city.today_income_cents)+income,
            today_expense_cents=(0 if minute_of_day==0 else city.today_expense_cents)+expense,
            income_remainder=incoming-income,expense_remainder=expense_due-requested,
            daily_income_cents=round(daily_income),daily_expense_cents=round(daily_expense),
            energy_kwh=energy,water_litres=water,food_servings=food,waste_backlog_kg=waste,wastewater_backlog_litres=wastewater,
            services=services,approval=approval,employment=employment,business_activity=activity,funding=funding,
            migration_remainder=migration,last_population_change=change)
