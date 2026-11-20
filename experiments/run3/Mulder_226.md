# Mulder_226

## Input

```text
Mulder: "Apparently Samsmom is the ignorant one.
She attacks what she clearly does not understand.
If her child has a true peanut allergy that is so severe, he shouldn't be flying,
since her argument is that any contact with peanut dust or oil would cause anaphylactic shock.
Since that possibility is very real even outside an airline cabin,
she's making her own argument for living in a bubble.
Facts are stubborn things,
and one of those facts is that the air onboard an airliner is cleaner than in most public buildings,
so there's very little, if any, real risk involved in flying on a jet where peanuts have been consumed before or are even being served now.
Another stubborn fact is that you can be desensitized to peanut allergies,
but if you're unwilling to do it, don't blame others for not bending to your petty fears.
Nobody has studied this subject,
so there's no hard data.
But we do know that the air onboard an airliner is much cleaner than people think.
Only one confirmed death onboard an airliner has been reported,
but it may have been as far back as 1998,
and it was an Eastern European airline."
 < this message is answering to > 
Samsmom: "I am utterly amazed at the ignorance displayed by some of those commenting here.
Allergies are not "perceived"
as Mulder suggests,
and it is ridiculous and unrealistic  to suggest that people with severe food allergies "live in a bubble".
No one who has an allergy chooses to be in this situation,
and walking onto an airplane where peanuts either are being consumed or have been consumed is like playing Russian Roulette.
We are talking about a SNACK ON AN AIRPLANE.
Can you really be complaining about your rights to eat a snack?!?
My son could DIE because you can't forgo a snack for two hours.
While we could drive everywhere we need to go for the rest of his life,
there may come a time when time constraints force us to fly.
No matter how much "responsibility we take", we cannot sufficiently protect him if people around us are eating any peanut product.
We always carry an epipen,
and feel that should be our responsibility.
But, again, that may not be enough to save his life.
Those autoinjectors can only buy us 1015 minutes,
barely enough time for a plane to request an emergency landing site.
He would be dead before we taxied to the gate.
FOR A SNACK!!
An outright ban should be in place."
```

## Run 3a

```text
POINTS (pass 1)
    1. [Mulder] Apparently Samsmom is the ignorant one.
    2. [Mulder] She attacks what she clearly does not understand.
    3. [Mulder] If her child has a true peanut allergy that is so severe, he shouldn't be flying,
    4. [Mulder] her argument is that any contact with peanut dust or oil would cause anaphylactic shock.
    5. [Mulder] that possibility is very real even outside an airline cabin,
    6. [Mulder] she's making her own argument for living in a bubble.
    7. [Mulder] one of those facts is that the air onboard an airliner is cleaner than in most public buildings,
    8. [Mulder] there's very little, if any, real risk involved in flying on a jet where peanuts have been consumed before or are even being served now.
    9. [Mulder] Another stubborn fact is that you can be desensitized to peanut allergies,
   10. [Mulder] if you're unwilling to do it, don't blame others for not bending to your petty fears.
   11. [Mulder] Nobody has studied this subject,
   12. [Mulder] there's no hard data.
   13. [Mulder] we do know that the air onboard an airliner is much cleaner than people think.
   14. [Mulder] Only one confirmed death onboard an airliner has been reported,
   15. [Mulder] it may have been as far back as 1998,
   16. [Mulder] it was an Eastern European airline.
   17. [Samsmom] Allergies are not "perceived"
as Mulder suggests,
   18. [Samsmom] it is ridiculous and unrealistic  to suggest that people with severe food allergies "live in a bubble".
   19. [Samsmom] No one who has an allergy chooses to be in this situation,
   20. [Samsmom] walking onto an airplane where peanuts either are being consumed or have been consumed is like playing Russian Roulette.
   21. [Samsmom] We are talking about a SNACK ON AN AIRPLANE.
   22. [Samsmom] Can you really be complaining about your rights to eat a snack?!?
   23. [Samsmom] My son could DIE because you can't forgo a snack for two hours.
   24. [Samsmom] While we could drive everywhere we need to go for the rest of his life,
   25. [Samsmom] there may come a time when time constraints force us to fly.
   26. [Samsmom] No matter how much "responsibility we take", we cannot sufficiently protect him if people around us are eating any peanut product.
   27. [Samsmom] We always carry an epipen,
   28. [Samsmom] feel that should be our responsibility.
   29. [Samsmom] that may not be enough to save his life.
   30. [Samsmom] Those autoinjectors can only buy us 1015 minutes,
   31. [Samsmom] barely enough time for a plane to request an emergency landing site.
   32. [Samsmom] He would be dead before we taxied to the gate.
   33. [Samsmom] An outright ban should be in place.

TREES (pass 2)   (n) = point numbers it comes from, [inferred] = nobody said it

1             [Mulder]  → attacks 5  Allergies are just perceived. [inferred]
                relevance: If allergies are merely perceived and not real medical conditions, there is no justification for a ban. [inferred]

2             [Mulder]  → attacks 5  People with severe food allergies should live in a bubble. [inferred]
                relevance: Allergy sufferers should isolate themselves to stay safe, rather than expecting airlines to implement bans. [inferred]

3             [Samsmom]  → attacks 1  Allergies are not "perceived" as Mulder suggests, (17)
                relevance: Since allergies are real medical conditions, they cannot be dismissed as mere perception. [inferred]

4             [Samsmom]  → attacks 2  it is ridiculous and unrealistic to suggest that people with severe food allergies "live in a bubble". (18)
                relevance: Isolating people with allergies is not a reasonable or realistic alternative to a ban. [inferred]
4.1             (branch) Having an allergy is not a choice.
4.1a              No one who has an allergy chooses to be in this situation, (19)
4.1b              [link] Since they did not choose to have an allergy, they should not be forced into an unrealistic lifestyle like living in a bubble. [inferred]

5             [Samsmom]  An outright ban should be in place. (33)
5.1             (branch) Peanut exposure on planes is highly dangerous and impossible to mitigate.
5.1a              walking onto an airplane where peanuts either are being consumed or have been consumed is like playing Russian Roulette. (20)
5.1b              No matter how much "responsibility we take", we cannot sufficiently protect him if people around us are eating any peanut product. (26)
5.1b.1              (branch) Emergency medication is not sufficient to guarantee survival during a flight.
5.1b.1a               We always carry an epipen, (27)
5.1b.1b               feel that should be our responsibility. (28)
5.1b.1c               that may not be enough to save his life. (29)
5.1b.1c.1               (branch) Epipens do not buy enough time for a safe emergency landing.
5.1b.1c.1a                Those autoinjectors can only buy us 1015 minutes, (30)
5.1b.1c.1b                barely enough time for a plane to request an emergency landing site. (31)
5.1b.1c.1c                He would be dead before we taxied to the gate. (32)
5.1b.1c.1d                [link] The short time bought by an epipen is insufficient for a plane to safely land and get him to a hospital. [inferred]
5.1b.1d               [link] Even though we take responsibility by carrying an epipen, it is not enough to ensure his survival on a plane. [inferred]
5.1c              [link] Because the risk is lethal and unmitigable, a ban is necessary. [inferred]
5.2             (branch) Giving up a snack is a minor inconvenience compared to a life.
5.2a              We are talking about a SNACK ON AN AIRPLANE. (21)
5.2b              Can you really be complaining about your rights to eat a snack?!? (22)
5.2c              My son could DIE because you can't forgo a snack for two hours. (23)
5.2d              [link] The minor inconvenience of skipping a snack for two hours is justified to prevent a child's death. [inferred]
5.3             (branch) Air travel is sometimes unavoidable.
5.3a              While we could drive everywhere we need to go for the rest of his life, (24)
5.3b              there may come a time when time constraints force us to fly. (25)
5.3c              [link] Because flying is sometimes unavoidable due to time constraints, driving is not a complete solution, so planes must be safe. [inferred]

6             [Mulder]  → attacks 5.1a  there's very little, if any, real risk involved in flying on a jet where peanuts have been consumed before or are even being served now. (8)
                relevance: Since the risk is actually very small, it is not highly dangerous like playing Russian Roulette. [inferred]
6.1             (branch) The air on airplanes is very clean.
6.1a              one of those facts is that the air onboard an airliner is cleaner than in most public buildings, (7)
6.1b              we do know that the air onboard an airliner is much cleaner than people think. (13)
6.2             (branch) There is no data and only one reported death to support the danger.
6.2a              there's no hard data. (12)
6.2a.1              (branch) The subject hasn't been studied.
6.2a.1a               Nobody has studied this subject, (11)
6.2b              Only one confirmed death onboard an airliner has been reported, (14)
6.2b.1              (branch) The reported death is old and from a potentially less safe airline.
6.2b.1a               it may have been as far back as 1998, (15)
6.2b.1b               it was an Eastern European airline. (16)
6.2c              [link] There is no hard data and the only known fatality is old and potentially unrepresentative, meaning there is no reliable evidence of high risk. [inferred]

7             [Mulder]  → attacks 4  she's making her own argument for living in a bubble. (6)
                relevance: Since her own premises logically require living in a bubble, she contradicts her claim that it is a ridiculous suggestion. [inferred]
7.1             (branch) The severe risk she describes exists everywhere.
7.1a              her argument is that any contact with peanut dust or oil would cause anaphylactic shock. (4)
7.1b              that possibility is very real even outside an airline cabin, (5)
7.1c              [link] If any contact causes anaphylactic shock and that risk is present everywhere, the only way to be safe is to live in a bubble. [inferred]

8             [Mulder]  → attacks 5.3b  If her child has a true peanut allergy that is so severe, he shouldn't be flying, (3)
                relevance: If the child's allergy is so severe that flying is inherently dangerous, time constraints do not justify forcing a flight. [inferred]
8.1             (branch) The risk of a severe reaction is everywhere outside a bubble.
8.1a              her argument is that any contact with peanut dust or oil would cause anaphylactic shock. (4)
8.1b              that possibility is very real even outside an airline cabin, (5)
8.1c              [link] Because the severe risk is everywhere, he cannot safely participate in activities like flying without being in a bubble. [inferred]

9             [Mulder]  → attacks 5  if you're unwilling to do it, don't blame others for not bending to your petty fears. (10)
                relevance: If you refuse to treat the allergy through desensitization, you have no right to demand that others change their behavior or implement bans. [inferred]
9.1             (branch) Desensitization is a valid option.
9.1a              Another stubborn fact is that you can be desensitized to peanut allergies, (9)

10            [Mulder]  → attacks 5  Apparently Samsmom is the ignorant one. (1)
                relevance: Her argument for a ban is based on a lack of understanding and should be dismissed. [inferred]
10.1            (branch) She attacks things she doesn't understand.
10.1a             She attacks what she clearly does not understand. (2)

```

## Run 3b

```text
POINTS (pass 1)
    1. [Mulder] If her child has a true peanut allergy that is so severe, he shouldn't be flying,
    2. [Mulder] her argument is that any contact with peanut dust or oil would cause anaphylactic shock.
    3. [Mulder] Since that possibility is very real even outside an airline cabin,
    4. [Mulder] she's making her own argument for living in a bubble.
    5. [Mulder] one of those facts is that the air onboard an airliner is cleaner than in most public buildings,
    6. [Mulder] there's very little, if any, real risk involved in flying on a jet where peanuts have been consumed before or are even being served now.
    7. [Mulder] Another stubborn fact is that you can be desensitized to peanut allergies,
    8. [Mulder] if you're unwilling to do it, don't blame others for not bending to your petty fears.
    9. [Mulder] Nobody has studied this subject,
   10. [Mulder] there's no hard data.
   11. [Mulder] we do know that the air onboard an airliner is much cleaner than people think.
   12. [Mulder] Only one confirmed death onboard an airliner has been reported,
   13. [Mulder] it may have been as far back as 1998,
   14. [Mulder] it was an Eastern European airline.
   15. [Samsmom] Allergies are not "perceived"
   16. [Samsmom] it is ridiculous and unrealistic  to suggest that people with severe food allergies "live in a bubble".
   17. [Samsmom] No one who has an allergy chooses to be in this situation,
   18. [Samsmom] walking onto an airplane where peanuts either are being consumed or have been consumed is like playing Russian Roulette.
   19. [Samsmom] We are talking about a SNACK ON AN AIRPLANE.
   20. [Samsmom] Can you really be complaining about your rights to eat a snack?!?
   21. [Samsmom] My son could DIE because you can't forgo a snack for two hours.
   22. [Samsmom] While we could drive everywhere we need to go for the rest of his life,
   23. [Samsmom] there may come a time when time constraints force us to fly.
   24. [Samsmom] No matter how much "responsibility we take", we cannot sufficiently protect him if people around us are eating any peanut product.
   25. [Samsmom] We always carry an epipen,
   26. [Samsmom] feel that should be our responsibility.
   27. [Samsmom] that may not be enough to save his life.
   28. [Samsmom] Those autoinjectors can only buy us 1015 minutes,
   29. [Samsmom] barely enough time for a plane to request an emergency landing site.
   30. [Samsmom] He would be dead before we taxied to the gate.
   31. [Samsmom] An outright ban should be in place.

TREES (pass 2)   (n) = point numbers it comes from, [inferred] = nobody said it

1             [Samsmom]  An outright ban on peanuts on airplanes should be in place. (31)
1.1             (branch) The risk is deadly and unmitigable, flying is sometimes necessary, and the cost to others is trivial.
1.1a              Walking onto an airplane where peanuts are consumed is like playing Russian Roulette; my son could die because passengers cannot forgo a snack. (18, 21)
1.1b              No matter how much responsibility we take, we cannot sufficiently protect him if people around us are eating peanut products. (24)
1.1b.1              (branch) Epipens do not buy enough time to survive a reaction on an airplane.
1.1b.1a               We always carry an epipen and feel that should be our responsibility, but it may not be enough to save his life. (25, 26, 27)
1.1b.1b               Autoinjectors can only buy 10 to 15 minutes. (28)
1.1b.1c               That is barely enough time for a plane to request an emergency landing site; he would be dead before taxied to the gate. (29, 30)
1.1c              While we could normally drive everywhere we need to go, time constraints may force us to fly. (22, 23)
1.1d              We are talking about a snack on an airplane; passengers should not be complaining about their right to eat a snack. (19, 20)
1.1e              [link] If a minor sacrifice by others prevents an unmitigable, deadly risk during necessary travel, a ban is justified. [inferred]

2             [Samsmom]  It is ridiculous and unrealistic to suggest that people with severe food allergies should "live in a bubble". (16)
2.1             (branch) Having an allergy is not a choice.
2.1a              No one who has an allergy chooses to be in this situation. (17)
2.1b              [link] If a condition is unchosen, it is unfair and unrealistic to expect those who suffer from it to isolate themselves completely. [inferred]

3             [Mulder]  → attacks 1.1a  Allergies are merely perceived. [inferred]
                relevance: If allergies are only perceived, they do not pose a real, deadly risk. [inferred]

4             [Samsmom]  → attacks 3  Allergies are real and not merely "perceived". (15)
                relevance: The danger is a true physical reality, not imagined. [inferred]

5             [Mulder]  → attacks 1.1a  There is very little, if any, real risk involved in flying on a jet where peanuts have been consumed before or are being served now. (6)
                relevance: If the risk is very low, flying is not like playing Russian Roulette and the deadly threat is overstated. [inferred]
5.1             (branch) The air is clean, there is no hard data of danger, and confirmed deaths are very rare.
5.1a              The air onboard an airliner is cleaner than in most public buildings, and much cleaner than people think. (5, 11)
5.1b              Nobody has studied this subject, so there is no hard data. (9, 10)
5.1c              Only one confirmed death onboard an airliner has been reported, which may have been as far back as 1998 on an Eastern European airline. (12, 13, 14)

6             [Mulder]  → attacks 2  If the child has such a severe allergy, he shouldn't be flying; based on her own argument, she is making a case for living in a bubble. (1, 4)
                relevance: Based on her own premises about the severity of the allergy, living in a bubble is the logical conclusion rather than a ridiculous suggestion. [inferred]
6.1             (branch) The risk of anaphylactic shock from contact exists everywhere.
6.1a              Her argument is that any contact with peanut dust or oil would cause anaphylactic shock. (2)
6.1b              That possibility of contact is very real even outside an airline cabin. (3)
6.1c              [link] If the child risks shock from dust everywhere, he cannot safely fly or go anywhere public, meaning he must live in a bubble. [inferred]

7             [Mulder]  → attacks 1.1b  You can be desensitized to peanut allergies; if you are unwilling to do it, do not blame others for not bending to your petty fears. (7, 8)
                relevance: The risk can be mitigated through desensitization, meaning individuals can protect themselves and should not demand that others change their behavior. [inferred]

```
