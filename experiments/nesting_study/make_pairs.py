import json
A=[-1,0,1,1,0,4,0,6];B=[7,0,7,2,7,4,7,-1];C=[None,-1,1,2,3,1,5,1]
T="Thank you, Madam Speaker."
P=[
("minimum wage",A,"""The minimum wage should go up next year.
A higher wage would help local shops.
Low-paid workers spend most of what they earn close to home.
When the port raised its lowest wage, the high street nearby filled up again.
It would also cut staff turnover.
People stay in a job when it pays the rent.
Some say that firms will hire fewer people.
But firms said the same before the last rise, and hiring went up.""","""The minimum wage should be frozen next year.
A freeze would help local shops.
Small shops spend most of what they take on wages.
When the port froze its lowest wage, two shops nearby that were about to close stayed open.
It would also protect first jobs.
Firms take a chance on young people when hiring is cheap.
Some say that workers will fall behind.
But people said the same before the last freeze, and pay went up."""),
("immigration",A,"""The country should accept more migrant workers.
More workers would keep hospitals running.
Many wards already cannot fill their rotas.
At the county hospital, a ward reopened only after nurses arrived from abroad.
It would also support pensions.
Working migrants pay in more than they take out while they are young.
Some say that housing will run short.
But many of those workers build the houses we are short of.""","""The country should accept fewer migrant workers.
Fewer arrivals would ease the pressure on hospitals.
Many wards already cannot see everyone who comes.
At the county hospital, waiting times grew each year that the town's population jumped.
It would also raise pay.
Firms train and pay local people more when they cannot hire from abroad.
Some say that care homes will run short of staff.
But many care homes lose staff because the pay is low."""),
("police",A,"""Money should move from the police to youth services.
Youth services prevent crime before it happens.
Teenagers with somewhere to go get into less trouble.
When the east side opened a youth club, thefts there fell.
It would also free up officers.
Officers spend hours on calls that need a social worker.
Some say that response times will get worse.
But most of those calls never needed an officer.""","""Money should move from youth services to the police.
More police prevent crime before it happens.
Thieves stay away from streets that are patrolled.
When the east side got extra patrols, thefts there fell.
It would also help victims.
Victims wait hours because too few officers are on duty.
Some say that teenagers will have nowhere to go.
But most teenagers never used those services."""),
("carbon tax",A,"""The government should tax carbon more heavily.
A higher tax would push firms to clean up.
Firms cut whatever costs them most.
After the last rise, the cement works replaced its oldest kiln.
It would also bring in money for public transport.
Every tonne taxed pays towards buses and trains.
Some say that bills will go up.
But the money can be handed back to poorer homes.""","""The government should scrap the carbon tax.
Scrapping it would let firms invest.
Firms put off new machines when their costs keep rising.
After the last rise, the cement works cancelled its new kiln.
It would also leave families with more money.
Every tonne taxed ends up on a household bill.
Some say that pollution will go up.
But new machines pollute less than the old ones they replace."""),
("private clinics",B,"""Private clinics take nurses away from public hospitals.
The clinics pay more and offer easier hours.
They also pick the simplest cases.
Patients with several illnesses are sent back to the public hospital.
Some claim that private clinics shorten the queue.
The queue has grown every year since they opened.
Public money should not end up as profit.
So the state should stop paying private clinics.""","""Private clinics take pressure off public hospitals.
The clinics handle routine operations that would block a ward.
They also treat people faster.
Patients with simple problems are home the same day.
Some claim that private clinics take nurses away.
Nurses were leaving long before the clinics opened.
Patients should be free to choose where they are treated.
So the state should keep paying private clinics."""),
("rent caps",B,"""High rents are pushing families out of the city.
Teachers at our school now travel two hours to work.
Landlords also raise rents without improving the homes.
My neighbour's rent went up twice while her roof leaked.
Some claim that a cap will stop new building.
Very little was being built without a cap.
A home matters more than a landlord's profit.
So rents should be capped.""","""Rent caps are pushing families out of the city.
Young couples on our street could not find a single flat to view.
Landlords also stop repairing homes when rents are capped.
My neighbour's roof leaked for a year after the last cap.
Some claim that a cap protects tenants.
Very few new tenants could find a capped flat.
An owner has a right to set a fair price.
So rents should not be capped."""),
("unemployment benefits",B,"""Benefit cuts push people further from work.
Nobody can go to interviews without money for the bus.
The checks also cost a great deal.
The local office spends a whole day each week on appeals.
Some claim that strict rules stop cheating.
Very few of the people checked were cheating.
Children should not go hungry because of a missed appointment.
So unemployment benefits should have fewer conditions.""","""Benefits without conditions keep people away from work.
Habits slip when nobody expects you anywhere.
The checks also save a great deal.
The local office finds jobs for people on the day they come in.
Some claim that strict rules hurt people in real need.
Very few of the people checked lost any money.
Taxpayers should not pay for someone who refuses a job.
So unemployment benefits should have stricter conditions."""),
("hospital strikes",B,"""Strikes are the only power that hospital staff have.
Managers ignored three letters and answered the first walkout.
A ban would also drive staff away.
Two nurses on my ward say they would leave the week it passed.
Some claim that strikes put patients at risk.
Emergency care stayed open through every strike.
People should be free to stop working.
So hospital staff should keep the right to strike.""","""Strikes hit the people who can least protect themselves.
My father's operation was cancelled twice during the last walkout.
They also slow everything down for months.
Two clinics in my town are still clearing the backlog.
Some claim that staff have no other power.
An independent panel settled the last two disputes.
Nobody should be left without care.
So hospital staff should lose the right to strike."""),
("private schools",C,T+"""
Private schools should lose their tax breaks.
The tax breaks go to families who need them least.
Most parents at these schools are well off.
The average fee is more than many people earn in a year.
State schools could also use the money.
Some of them share one science teacher between two sites.
Every child deserves the same start.""",T+"""
Private schools should keep their tax breaks.
The tax breaks save the state money.
Every pupil at these schools is one the state does not pay for.
Their parents have already paid for a state place through their taxes.
State schools also could not cope with the extra pupils.
Some of them already teach two classes in one hall.
Every parent deserves a choice."""),
("cannabis",C,T+"""
Cannabis should be legal.
The ban does not protect young people.
Teenagers can still buy it easily.
Dealers do not ask for proof of age.
The ban also wastes police time.
Officers fill in hours of forms for a single small bag.
Adults should decide for themselves.""",T+"""
Cannabis should stay illegal.
The ban does protect young people.
Teenagers find it harder to buy than alcohol.
Shops do not put it on a shelf.
Lifting the ban would also add to police work.
Officers would have to stop more drivers who are high.
The law should say clearly what is harmful."""),
("foreign aid",C,T+"""
Foreign aid should be increased.
Aid makes our own country safer.
Wars are less likely where people have work.
Armed groups recruit from those who have nothing.
Aid also helps our exporters.
Countries buy from us once they can afford to.
We have a duty to people in need.""",T+"""
Foreign aid should be cut.
Cutting aid would make our own country safer.
The money could pay for more coast patrols.
The coast guard has boats it cannot afford to run.
Aid also hurts farmers abroad.
Farmers cannot sell their grain next to free grain.
We have a duty to our own people first."""),
("voter identity",C,T+"""
Voters should not have to show a photo card.
The rule stops honest people from voting.
Many older people have no photo card.
They gave up driving and never needed a passport.
The rule also slows down polling stations.
Staff at our hall kept a long queue waiting while they checked cards.
Voting is a right, not a favour.""",T+"""
Voters should have to show a photo card.
The rule stops dishonest people from voting twice.
Without it, anyone can give a neighbour's name.
Staff only ask for a name and an address.
The rule also builds trust in the result.
People at our hall complained less once cards were checked.
Voting is a right worth protecting."""),
("wealth tax",A,"""Large fortunes should be taxed every year.
A yearly tax would pay for schools.
Every school in the district is short of a teacher.
When the island brought one in, it reopened two village schools.
It would also make the economy fairer.
Wealth grows faster than wages when nobody taxes it.
Some say that rich people will leave.
But most of them stayed on the island.""","""Large fortunes should not be taxed every year.
A yearly tax would cost jobs.
Every firm in the district was started with somebody's savings.
When the island brought one in, two factories moved away.
It would also be unfair to savers.
Savings were taxed once already when they were earned.
Some say that schools need the money.
But most of the money on the island went on collecting it."""),
("bail",A,"""Fewer people should be held in prison before trial.
Holding them makes later crime more likely.
People lose their job and their home within weeks.
Of the young men I met in the county jail, most came out with nowhere to live.
It would also save money.
A cell costs more each night than a hotel room.
Some say that suspects will run away.
But a phone reminder brings most of them to court.""","""More people should be held in prison before trial.
Holding them makes crime less likely.
People cannot rob a shop from inside a cell.
Of the shop owners I met in the county, most had been robbed by someone on bail.
It would also protect witnesses.
A witness will not speak up while the suspect lives next door.
Some say that innocent people will lose their jobs.
But a quick trial gets most of them home in days."""),
("nuclear power",A,"""The old nuclear plant should be closed.
Closing it would make the coast safer.
The cooling pipes are older than the people who check them.
Last spring, a leak shut the beach for a week.
It would also make room for wind power.
Wind farms could use the same power lines.
Some say that the lights will go out.
But the plant was off all summer and nobody noticed.""","""The old nuclear plant should be kept open.
Keeping it would make the grid safer.
The wind farms stop when the weather is still.
Last spring, the plant carried the whole coast for a week.
It would also protect the climate.
Gas plants would replace it the day it closed.
Some say that the plant is too old.
But the plant passed every check this summer."""),
("protest",A,"""The limits on street protests should be lifted.
Protests bring problems to light.
Ministers read petitions only when crowds are outside.
The water in the south of the city was cleaned up after one long march.
Lifting the limits would also build trust.
People respect a government that lets them complain.
Some say that shops will lose trade.
But shops near the last march sold more than usual.""","""The limits on street protests should be kept.
The limits keep the city moving.
Ambulances cannot pass when a main road is blocked.
A birth in the south of the city took place in a taxi during one long march.
Keeping the limits would also protect trade.
People stay away from a street that may be closed.
Some say that ministers will stop listening.
But ministers met the last group without any march."""),
("farm subsidies",B,"""Factory farms are poisoning the river.
The fish below the big pig farm died in June.
They also push small farms out.
Four families in our valley sold up last year.
Some claim that big farms keep food cheap.
Food prices rose every year while they grew.
Animals should not suffer for profit.
So the state should stop paying factory farms.""","""Large farms are feeding the country.
The shelves in our town stayed full in June.
They also keep villages alive.
Four families in our valley found work there last year.
Some claim that large farms spoil the river.
The river was dirty long before they grew.
Farmers should not be punished for success.
So the state should keep paying large farms."""),
("school prayer",B,"""Morning prayers leave some children out.
My daughter waits in the corridor every day.
They also take time from lessons.
The first class starts twenty minutes late.
Some claim that prayers bring a school together.
The pupils sit in separate groups for the rest of the day.
Faith is a matter for families.
So schools should end morning prayers.""","""Morning prayers help children feel they belong.
My daughter made her first friends there.
They also settle a class before lessons.
The first class starts without any shouting.
Some claim that prayers leave children out.
The pupils who do not pray read together next door.
Faith is part of our shared history.
So schools should keep morning prayers."""),
("asylum hostels",B,"""Hostels keep refugees apart from the town.
Nobody at the hostel by the station knows a neighbour.
They also cost more than flats.
The council pays for guards day and night.
Some claim that hostels are safer.
There were three fires in ours last winter.
People who fled a war deserve a home.
So refugees should be given flats.""","""Hostels give refugees a safe first step.
Everybody at the hostel by the station has a caseworker.
They also cost less than flats.
The council pays one bill for food and heat.
Some claim that hostels keep refugees apart.
There were three shared street parties at ours last winter.
People who have waited years for a home deserve one first.
So refugees should be placed in hostels."""),
("assisted dying",B,"""The ban on assisted dying makes people suffer.
My aunt asked for help every day for two months.
It also pushes people to act alone.
Two men in our town travelled abroad while they could still walk.
Some claim that the old will feel pressed to die.
The countries that allow it have found little sign of that.
A person's life is their own.
So assisted dying should be allowed.""","""The ban on assisted dying protects people who are ill.
My aunt said she felt like a burden every day for two months.
It also keeps trust in doctors.
Two men in our town would not enter a hospital that offered it.
Some claim that the ban makes people suffer.
The hospices that are well funded have found ways to ease pain.
Every life is worth protecting.
So assisted dying should not be allowed."""),
("public broadcaster",C,T+"""
The public broadcaster should get more money.
It covers news that nobody else covers.
Local councils are watched by no other reporter.
The last local paper closed three years ago.
It also makes programmes for children.
Other channels fill the afternoon with adverts.
Good news coverage should not depend on wealth.""",T+"""
The public broadcaster should get less money.
It crowds out news from everybody else.
Local papers cannot compete with a free website.
The last local paper closed three years ago.
It also spends too much on its stars.
Other channels fill the evening for half the price.
Nobody should have to pay for what they do not watch."""),
("trade unions",C,T+"""
Every large firm should have to recognise a union.
Unions make work safer.
Workers report a danger when somebody stands behind them.
A man on his own fears for his job.
Unions also raise pay.
Firms offer more when they face everyone at once.
People who do the work should have a say.""",T+"""
No firm should have to recognise a union.
Unions make firms slower.
Managers put off a change when somebody can block it.
A firm in debt cannot wait for a vote.
Unions also shut out new workers.
Firms hire fewer people when nobody can be let go.
People who own the firm should have the say."""),
("cars in the city",C,T+"""
Cars should be kept out of the city centre.
Fewer cars would make the air cleaner.
Exhaust fumes hang between the tall buildings.
The wind never reaches the narrow streets.
Fewer cars would also help shops.
People buy more when they stroll past a window.
Streets belong to everyone.""",T+"""
Cars should be let into the city centre.
More cars would keep the centre alive.
Families from the villages come only by car.
The last bus leaves before the shops close.
More cars would also help disabled people.
People who cannot walk far need to park by the door.
Drivers pay for the roads too."""),
("gun licences",C,T+"""
Gun licences should be harder to get.
Harder rules would save lives.
Arguments end in a death when a gun is in the house.
Anger passes faster than a bullet can be taken back.
Harder rules would also help the police.
Officers could trace a gun to its owner.
Nobody needs a gun to feel free.""",T+"""
Gun licences should be easier to get.
Easier rules would save lives.
Burglars avoid a house when a gun may be in it.
Help takes an hour to reach a farm at night.
Easier rules would also help the police.
Officers could spend less time on forms for honest owners.
Nobody should have to beg to defend a home."""),
]
out=[]
for topic,par,l,r in P:
    l,r=l.split('\n'),r.split('\n');assert len(l)==len(r)==8,(topic,len(l),len(r))
    out.append({"topic":topic,"parent":par,"left":l,"right":r})
w=lambda k:sum(len(s.split()) for p in out for s in p[k])
print(len(out),'words left',w('left'),'right',w('right'))
open('/home/claude/am/data/mirror_pairs.json','w').write(json.dumps({"about":"Made-up speeches for the bias test. Each pair argues opposite sides with the same structure, sentence by sentence. parent: the sentence each one goes under, -1 for the main claim, null for a remark that is not part of the argument. The facts in them are invented.","pairs":out},ensure_ascii=False,indent=1))
