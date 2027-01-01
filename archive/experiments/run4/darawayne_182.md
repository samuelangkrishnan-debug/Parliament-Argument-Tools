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

## Run 4a

```text
POINTS (pass 1)
    1. [darawayne] This is the same as bumping and should be compensated (punishment to the airlines) as such.
    2. [darawayne] It is not just the five hours, though that is bad enough
    3. [darawayne] it is all the other inconveniences, arriving late at night, having to cancel engagements, having to call a cab for a long ride vs bus transportation, and a myriad other inconveniences for which the airlines in their hubris currently accepts no responsibility.
    4. [drgreg] I believe airlines should be forced to fully reimburse confirmed passengers whenever the airline changes flight schedules after booking.
    5. [drgreg] I frequently reserve flights up to one year in advance, in order to secure the lowest price and best seat.
    6. [drgreg] I do this even though the airline will charge me $150 (plus fare difference) to change my itinerary for personal reasons once booked.
    7. [drgreg] the airline frequently change flight schedules for confirmed passengers without compensation, nor consideration of passengers' plans.
    8. [drgreg] a trip to Europe on United Airlines has now been changed 7 times by the airline since I confirmed my reservation in December 2009.
    9. [drgreg] The resulting changes have added nearly 5 hours to the total trip
   10. [drgreg] I'm now required to leave at 3AM for the airport (instead of my original departure of 8AM), and I return after midnight, rather than a more reasonable 10:30PM.
   11. [drgreg] United Airlines has not offered to waive the change fee, nor provide seats on alternate dates or airline partners.
   12. [drgreg] If I'm required to pay exorbitant fees to the airlines to change my original itinerary, due to personal circumstances, then the airlines should also be required to compensate inconvenienced passengers in full AND provide satisfactory alternate travel arrangements comparable to the original flight schedule.
   13. [drgreg] Perhaps this would force the airlines to recognize the hardships they create for passengers when schedules are revised after passengers have already received confirmed flights and make related travel arrangements.

TREES (pass 2)   (n) = point numbers it comes from, [inferred] = nobody said it

1             [darawayne]  Schedule changes by airlines are the same as bumping and should be compensated as a punishment to the airlines. (1)
1.1             (branch) Schedule changes cause severe inconveniences that airlines refuse to take responsibility for.
1.1a              The extra five hours of travel time caused by schedule changes is bad enough. (2)
1.1b              There are a myriad of other inconveniences as well, such as arriving late at night, canceling engagements, and having to take a cab instead of a bus. (3)
1.1c              Airlines, in their hubris, currently accept no responsibility for these myriad inconveniences. (3)
1.1d              [link] Because schedule changes cause severe inconveniences for which airlines accept no responsibility, they are equivalent to bumping and should be compensated as a punishment. [inferred]

2             [drgreg]  Airlines should be forced to fully reimburse confirmed passengers and provide satisfactory alternate travel arrangements whenever they change flight schedules after booking. (4, 12)
2.1             (branch) Fairness demands airlines compensate passengers, just as passengers must pay fees to change.
2.1a              Passengers frequently reserve flights up to one year in advance to secure the lowest price and best seat. (5)
2.1b              Airlines charge passengers exorbitant fees ($150 plus fare difference) to change their itinerary for personal reasons once booked. (6)
2.1c              [link] If passengers are required to pay exorbitant fees to change their itineraries due to personal circumstances, then airlines should also be required to compensate passengers in full and provide alternate arrangements when they change schedules. (12)
2.2             (branch) Compensating passengers would force airlines to recognize the hardships they cause and change their behavior.
2.2a              Airlines frequently change flight schedules for confirmed passengers without compensation, nor consideration of passengers' plans. (7)
2.2a.1              (branch) A specific example of drastic schedule changes without compensation.
2.2a.1a               A trip to Europe on United Airlines has been changed 7 times by the airline since the reservation was confirmed in December 2009. (8)
2.2a.1b               The resulting changes added nearly 5 hours to the total trip, requiring a 3AM departure instead of 8AM, and a return after midnight instead of 10:30PM. (9, 10)
2.2a.1c               United Airlines has not offered to waive the change fee, nor provide seats on alternate dates or airline partners. (11)
2.2a.1d               [link] These experiences demonstrate that airlines frequently change schedules in ways that drastically disregard passengers' plans and offer no compensation. [inferred]
2.2b              Forcing airlines to compensate passengers would perhaps force them to recognize the hardships they create when revising schedules and make related travel arrangements. (13)
2.2c              [link] Since airlines cause uncompensated hardships by changing schedules, implementing a policy of forced compensation is justified as a way to force them to recognize these hardships and adjust their practices. [inferred]

```

## Run 4b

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

1             [drgreg]  Airlines should fully reimburse confirmed passengers and provide satisfactory alternate travel arrangements when they change flight schedules after booking. (4, 13)
1.1             (branch) Reciprocity requires airlines to pay for changes just as passengers do.
1.1a              Passengers are charged exorbitant fees, such as $150 plus the fare difference, to change an itinerary for personal reasons once booked. (6)
1.1b              [link] If passengers are required to pay exorbitant fees to change their original itinerary, then airlines should also be required to compensate passengers and provide alternate arrangements when they change schedules. (13)
1.2             (branch) Compensation would force airlines to recognize the hardships they cause.
1.2a              Requiring compensation would force airlines to recognize the hardships they create for passengers when schedules are revised and make related travel arrangements. (14)
1.2a.1              (branch) Airlines cause severe travel disruptions with no consideration for passengers.
1.2a.1a               Passengers frequently reserve flights up to one year in advance in order to secure the lowest price and best seat. (5)
1.2a.1b               Airlines frequently change flight schedules for confirmed passengers without compensation or consideration of passengers' plans. (7)
1.2a.1c               For example, a trip to Europe on United Airlines has been changed 7 times by the airline since the reservation was confirmed. (8)
1.2a.1d               The resulting changes added nearly 5 hours to the total trip. (9)
1.2a.1e               The passenger is now required to leave for the airport at 3AM instead of the original departure of 8AM. (10)
1.2a.1f               The return flight arrives after midnight, rather than a more reasonable 10:30PM. (11)
1.2a.1g               United Airlines has not offered to waive the change fee or provide seats on alternate dates or airline partners. (12)
1.2a.1h               [link] The fact that airlines disregard long-standing reservations and cause extreme scheduling problems without offering assistance demonstrates that their schedule revisions create significant hardships. [inferred]
1.2b              [link] Policies that force airlines to recognize and deter the hardships they cause to passengers should be enacted. [inferred]

2             [darawayne]  Airline schedule changes are the same as bumping and should be compensated as a punishment to the airlines. (1)
2.1             (branch) Schedule changes cause a myriad of uncompensated inconveniences beyond just time.
2.1a              The inconvenience is not just the five added hours, although that is bad enough. (2)
2.1b              The changes cause a myriad of other inconveniences, such as arriving late at night, canceling engagements, and having to take a cab instead of a bus, for which airlines in their hubris accept no responsibility. (3)
2.1c              [link] Because schedule changes cause severe and varied inconveniences that airlines take no responsibility for, they are equivalent to bumping and warrant punitive compensation. [inferred]

```
