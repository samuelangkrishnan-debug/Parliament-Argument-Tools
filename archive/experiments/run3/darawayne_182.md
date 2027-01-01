# darawayne_182

## Input

```text
darawayne: "This is the same as bumping and should be compensated (punishment to the airlines) as such.
It is not just the five hours, though that is bad enough; it is all the other inconveniences, arriving late at night, having to cancel engagements, having to call a cab for a long ride vs bus transportation, and a myriad other inconveniences for which the airlines in their hubris currently accepts no responsibility."
 < this message is answering to > 
drgreg: "I believe airlines should be forced to fully reimburse confirmed passengers whenever the airline changes flight schedules after booking.
I frequently reserve flights up to one year in advance, in order to secure the lowest price and best seat.
I do this even though the airline will charge me $150 (plus fare difference) to change my itinerary for personal reasons once booked.
However, the airline frequently change flight schedules for confirmed passengers without compensation, nor consideration of passengers' plans.
For example, a trip to Europe on United Airlines has now been changed 7 times by the airline since I confirmed my reservation in December 2009.
The resulting changes have added nearly 5 hours to the total trip, plus I'm now required to leave at 3AM for the airport (instead of my original departure of 8AM), and I return after midnight, rather than a more reasonable 10:30PM.
In addition, United Airlines has not offered to waive the change fee, nor provide seats on alternate dates or airline partners.
If I'm required to pay exorbitant fees to the airlines to change my original itinerary, due to personal circumstances, then the airlines should also be required to compensate inconvenienced passengers in full AND provide satisfactory alternate travel arrangements comparable to the original flight schedule.
Perhaps this would force the airlines to recognize the hardships they create for passengers when schedules are revised after passengers have already received confirmed flights and make related travel arrangements."
```

## Run 3a

```text
POINTS (pass 1)
    1. [darawayne] This is the same as bumping and should be compensated (punishment to the airlines) as such.
    2. [darawayne] It is not just the five hours, though that is bad enough
    3. [darawayne] it is all the other inconveniences, arriving late at night, having to cancel engagements, having to call a cab for a long ride vs bus transportation, and a myriad other inconveniences for which the airlines in their hubris currently accepts no responsibility.
    4. [drgreg] I believe airlines should be forced to fully reimburse confirmed passengers whenever the airline changes flight schedules after booking.
    5. [drgreg] I frequently reserve flights up to one year in advance, in order to secure the lowest price and best seat.
    6. [drgreg] I do this even though the airline will charge me $150 (plus fare difference) to change my itinerary for personal reasons once booked.
    7. [drgreg] the airline frequently change flight schedules for confirmed passengers without compensation, nor consideration of passengers' plans.
    8. [drgreg] For example, a trip to Europe on United Airlines has now been changed 7 times by the airline since I confirmed my reservation in December 2009.
    9. [drgreg] The resulting changes have added nearly 5 hours to the total trip
   10. [drgreg] I'm now required to leave at 3AM for the airport (instead of my original departure of 8AM)
   11. [drgreg] I return after midnight, rather than a more reasonable 10:30PM.
   12. [drgreg] United Airlines has not offered to waive the change fee, nor provide seats on alternate dates or airline partners.
   13. [drgreg] If I'm required to pay exorbitant fees to the airlines to change my original itinerary, due to personal circumstances, then the airlines should also be required to compensate inconvenienced passengers in full AND provide satisfactory alternate travel arrangements comparable to the original flight schedule.
   14. [drgreg] Perhaps this would force the airlines to recognize the hardships they create for passengers when schedules are revised after passengers have already received confirmed flights and make related travel arrangements.

TREES (pass 2)   (n) = point numbers it comes from, [inferred] = nobody said it

1             [drgreg]  Airlines should be forced to fully reimburse confirmed passengers and provide satisfactory alternate travel arrangements when they change flight schedules after booking. (4, 13)
1.1             (branch) It is only fair since airlines hold passengers to strict penalties for changes.
1.1a              Passengers frequently reserve flights far in advance to secure the lowest price and best seat. (5)
1.1b              Passengers accept this long wait even though they are charged exorbitant fees to change their itinerary for personal reasons once booked. (6)
1.1c              [link] If passengers are required to pay exorbitant fees to change itineraries, airlines should also be required to compensate inconvenienced passengers when making changes. (13)
1.2             (branch) Airlines frequently cause uncompensated hardship by changing schedules.
1.2a              Airlines frequently change flight schedules for confirmed passengers without compensation or consideration of passengers' plans. (7)
1.2a.1              (branch) A trip to Europe demonstrates the frequent changes and lack of accommodation.
1.2a.1a               A trip to Europe on United Airlines was changed 7 times by the airline since the reservation was confirmed. (8)
1.2a.1b               The changes added nearly 5 hours to the total trip. (9)
1.2a.1c               The passenger was required to leave at 3AM instead of the original departure of 8AM. (10)
1.2a.1d               The passenger had to return after midnight instead of a more reasonable 10:30PM. (11)
1.2a.1e               United Airlines did not offer to waive the change fee or provide seats on alternate dates or airline partners. (12)
1.2a.1f               [link] These experiences are a prime example of airlines repeatedly changing schedules without compensation or consideration for the passenger. [inferred]
1.3             (branch) Compensation would incentivize airlines to improve their practices.
1.3a              Requiring compensation would force airlines to recognize the hardships they create when revising schedules and make related travel arrangements. (14)

2             [darawayne]  Schedule changes are the same as bumping and should be compensated as a punishment to the airlines. (1)
2.1             (branch) Schedule changes cause severe, uncompensated inconveniences beyond just added travel time.
2.1a              The hardship goes beyond the five hours added to the trip, although that alone is bad enough. (2)
2.1b              Schedule changes involve myriad other inconveniences, such as arriving late at night, canceling engagements, and taking a cab instead of a bus, for which airlines currently accept no responsibility. (3)
2.1c              [link] The severe nature of these uncompensated inconveniences makes schedule changes functionally equivalent to bumping. [inferred]

```

## Run 3b

```text
POINTS (pass 1)
    1. [darawayne] This is the same as bumping and should be compensated (punishment to the airlines) as such.
    2. [darawayne] It is not just the five hours, though that is bad enough; it is all the other inconveniences, arriving late at night, having to cancel engagements, having to call a cab for a long ride vs bus transportation, and a myriad other inconveniences for which the airlines in their hubris currently accepts no responsibility.
    3. [drgreg] I believe airlines should be forced to fully reimburse confirmed passengers whenever the airline changes flight schedules after booking.
    4. [drgreg] I frequently reserve flights up to one year in advance, in order to secure the lowest price and best seat.
    5. [drgreg] I do this even though the airline will charge me $150 (plus fare difference) to change my itinerary for personal reasons once booked.
    6. [drgreg] the airline frequently change flight schedules for confirmed passengers without compensation, nor consideration of passengers' plans.
    7. [drgreg] For example, a trip to Europe on United Airlines has now been changed 7 times by the airline since I confirmed my reservation in December 2009.
    8. [drgreg] The resulting changes have added nearly 5 hours to the total trip, plus I'm now required to leave at 3AM for the airport (instead of my original departure of 8AM), and I return after midnight, rather than a more reasonable 10:30PM.
    9. [drgreg] United Airlines has not offered to waive the change fee, nor provide seats on alternate dates or airline partners.
   10. [drgreg] If I'm required to pay exorbitant fees to the airlines to change my original itinerary, due to personal circumstances, then the airlines should also be required to compensate inconvenienced passengers in full AND provide satisfactory alternate travel arrangements comparable to the original flight schedule.
   11. [drgreg] Perhaps this would force the airlines to recognize the hardships they create for passengers when schedules are revised after passengers have already received confirmed flights and make related travel arrangements.

TREES (pass 2)   (n) = point numbers it comes from, [inferred] = nobody said it

1             [drgreg]  Airlines should be forced to fully reimburse confirmed passengers and provide satisfactory alternate travel arrangements whenever they change flight schedules after booking. (3, 10)
1.1             (branch) It is unfair that passengers pay high fees for changes while airlines change schedules without penalty.
1.1a              Passengers frequently reserve flights up to one year in advance to secure the lowest price and best seat. (4)
1.1b              Passengers are charged exorbitant fees, such as $150 plus fare differences, to change their itineraries for personal reasons once booked. (5, 10)
1.1c              Airlines frequently change flight schedules for confirmed passengers without compensation or consideration of passengers' plans. (6)
1.1d              [link] If passengers are required to pay exorbitant fees to change itineraries, airlines should also be required to compensate passengers when they change schedules. (10)
1.2             (branch) Requiring compensation would incentivize airlines to avoid creating hardships for passengers.
1.2a              Forcing airlines to compensate passengers would force them to recognize the hardships they create when revising schedules and make related travel arrangements. (11)
1.2a.1              (branch) Airlines currently cause severe, uncompensated hardships for passengers through schedule changes.
1.2a.1a               A trip to Europe on United Airlines was changed 7 times since the reservation was confirmed. (7)
1.2a.1b               The changes added nearly 5 hours to the trip and forced an unreasonable 3AM departure and after-midnight return. (8)
1.2a.1c               United Airlines did not offer to waive the change fee or provide seats on alternate dates or airline partners. (9)
1.2a.1d               [link] These examples demonstrate the severe hardships airlines currently impose without taking responsibility. [inferred]

2             [darawayne]  Airline schedule changes are the same as bumping and should be compensated as a punishment to the airlines. (1)
2.1             (branch) The severe inconveniences caused by schedule changes justify treating them like bumping.
2.1a              Schedule changes cause a myriad of inconveniences beyond just an extra five hours of travel, such as arriving late at night, cancelling engagements, and taking long cab rides instead of buses. (2)
2.1b              Airlines in their hubris currently accept no responsibility for these inconveniences. (2)
2.1c              [link] The severity of these unacknowledged inconveniences makes schedule changes equivalent to bumping and warrants compensation as punishment. [inferred]

```
