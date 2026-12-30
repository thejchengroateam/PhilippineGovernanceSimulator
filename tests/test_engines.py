from dataclasses import asdict,replace
import json
import math
import time
import pytest
from philippine_governance_simulator.engines.city import CityEngine,create_city,city_from_dict,HouseholdGroup
from philippine_governance_simulator.engines.time import ClockState,TimeEngine


def test_city_populates_every_required_sector_and_exact_population():
    city=create_city(24000,48.6,seed=42)
    assert city.population==24000
    assert city.household_count>5000
    assert len({g.members for g in city.households})>=3
    for kind in ('government_office','power_plant','water_plant','police_station','health_center','hospital','grocery','palengke'):
        assert city.facility_count(kind)>0
        assert city.capacity(kind)>0
    assert {b.kind for b in city.businesses}=={'retail','services','industry'}
    assert city.water_litres==24000*120*3
    assert city.food_servings==24000*3*5
    assert city.cash_cents==4_860_000_000
    assert create_city(24000,48.6,seed=42)==city


def test_minute_changes_services_wealth_and_treasury_with_balanced_ledger():
    initial=create_city(24000,48.6)
    city=CityEngine.advance(initial,60)
    assert city.elapsed_minutes==60
    assert city.cash_cents!=initial.cash_cents
    assert city.total_income_cents>0 and city.total_expense_cents>0
    assert city.cash_cents==city.initial_cash_cents+city.total_income_cents-city.total_expense_cents
    assert city.households[0].cash_per_household!=initial.households[0].cash_per_household
    assert city.approval!=initial.approval
    assert all(0<=value<=100 for value in city.services)
    assert len(set(city.services))>1


def test_partitioned_steps_are_identical_and_json_resume_is_deterministic():
    initial=create_city(3200,2.8,seed=10)
    one=CityEngine.advance(initial,120)
    split=CityEngine.advance(CityEngine.advance(initial,30),90)
    assert one==split
    restored=city_from_dict(json.loads(json.dumps(asdict(split))))
    assert CityEngine.advance(restored,60)==CityEngine.advance(one,60)


def test_utility_outage_depletes_stock_and_reduces_business_output():
    initial=create_city(3200,2.8)
    facilities=tuple(replace(f,capacity_per_day=0) if f.kind in ('power_plant','water_plant') else f for f in initial.facilities)
    broken=replace(initial,facilities=facilities,energy_kwh=0,water_litres=0)
    city=CityEngine.advance(broken,120)
    healthy=CityEngine.advance(initial,120)
    assert city.services[0]==0 and city.services[1]==0
    assert city.business_activity<healthy.business_activity
    assert city.total_income_cents<healthy.total_income_cents
    assert city.approval<healthy.approval
    assert city.energy_kwh>=0 and city.water_litres>=0


def test_no_cash_means_no_overdraft_and_reduced_public_service_funding():
    initial=create_city(3200,0)
    facilities=tuple(replace(f,daily_cost_cents=f.daily_cost_cents*1000) for f in initial.facilities)
    city=CityEngine.advance(replace(initial,facilities=facilities),120)
    assert city.cash_cents>=0
    assert city.funding<.1
    assert city.total_expense_cents<=city.total_income_cents
    assert city.services[5]<20


def test_daily_migration_and_calendar_rollover_update_population():
    initial=create_city(3200,2.8)
    city=CityEngine.advance(initial,1440)
    assert city.population==sum(g.households*g.members for g in city.households)
    assert city.elapsed_minutes==1440
    assert city.today_income_cents<city.total_income_cents
    assert all(g.households>0 for g in city.households)


@pytest.mark.parametrize('population',[1000,3200,5600,12000,24000,96000,1_860_000])
def test_city_generation_accounts_for_every_resident(population):
    assert create_city(population,48.6).population==population


def test_time_is_frame_rate_independent_and_not_wall_clock():
    start=ClockState()
    whole,minutes=TimeEngine.advance(start,60)
    state=start
    count=0
    for _ in range(3600):
        state,advanced=TimeEngine.advance(state,1/60)
        count+=advanced
    assert count==minutes==60
    assert state.elapsed_minutes==whole.elapsed_minutes
    assert state.now.isoformat()=='2035-07-01T09:00:00'


def test_pause_speed_change_and_partial_minutes_are_preserved():
    partial,_=TimeEngine.advance(ClockState(),.4)
    paused=replace(partial,paused=True)
    assert TimeEngine.advance(paused,100)==(paused,0)
    resumed=replace(paused,paused=False,speed=5)
    state,minutes=TimeEngine.advance(resumed,.12)
    assert minutes==1
    assert state.minute_fraction==pytest.approx(0)
    rollover,_=TimeEngine.advance(ClockState(speed=120),8)
    assert rollover.now.isoformat()=='2035-07-02T00:00:00'


@pytest.mark.parametrize('bad',[-1,float('inf'),float('nan'),True])
def test_bad_real_time_rejected(bad):
    with pytest.raises(ValueError):TimeEngine.advance(ClockState(),bad)


def test_bad_saved_city_ledger_or_entities_rejected():
    city=create_city(3200,2.8)
    for change in ({'cash_cents':1},{'services':[200]*8},{'households':[]},{'approval':float('nan')}):
        raw=json.loads(json.dumps(asdict(city)))
        raw.update(change)
        with pytest.raises(ValueError):city_from_dict(raw)


def test_city_world_is_kept_small_and_unlimited_growth_does_not_create_huge_saves():
    from dataclasses import asdict
    city=create_city(1_860_000,48.6)
    assert len(json.dumps(asdict(city)))<100_000
    assert len(city.households)<=24


def test_thirty_day_run_remains_finite_and_balanced():
    city=CityEngine.advance(create_city(1000,2.8),1440*30)
    assert city.cash_cents==city.initial_cash_cents+city.total_income_cents-city.total_expense_cents
    assert city.population>0
    assert 0<=city.approval<=100
    assert math.isfinite(city.water_litres) and city.water_litres>=0


def test_migration_supports_valid_cities_without_four_person_households():
    city=create_city(3200,2.8)
    groups=tuple(replace(g,members=3,workers=min(g.workers,3)) for g in city.households)
    result=CityEngine.advance(replace(city,households=groups),1440*2)
    assert result.population==sum(g.members*g.households for g in result.households)
    assert result.last_population_change % 3==0


def test_bad_district_count_rejected_before_rendering():
    raw=json.loads(json.dumps(asdict(create_city(3200,2.8))))
    raw['districts']=raw['districts'][:3]
    with pytest.raises(ValueError):city_from_dict(raw)
