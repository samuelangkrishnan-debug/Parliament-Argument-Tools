# mfball__143

## Input

```text
mfball: "we listen to the top five Democrats
the Republicans had the top eleven or so in their debate
Chafee seemed like a trainwreck in the debate
O'Malley did alright
You might be right about his chances at getting the nomination
some candidates' chances could be influenced greatly by the amount of media coverage they're getting
People were swearing up and down that Bernie didn't have a shot
no one had ever heard of him
Hillary was the only one getting airtime
now he's getting a lot of attention
 he's a competitive candidate
 I don't know a lot about O'Malley
nobody's been talking about him or interviewing him
I don't think he came off as a "sideshow" candidate in the debate
If he started getting more attention, I imagine he could probably pull numbers at least as good as the lowest of the Republicans that are still being talked about"
```

## Run 3a

```text
POINTS (pass 1)
    1. [mfball] Chafee seemed like a trainwreck in the debate
    2. [mfball] O'Malley did alright
    3. [mfball] You might be right about his chances at getting the nomination
    4. [mfball] some candidates' chances could be influenced greatly by the amount of media coverage they're getting
    5. [mfball] People were swearing up and down that Bernie didn't have a shot
    6. [mfball] no one had ever heard of him
    7. [mfball] Hillary was the only one getting airtime
    8. [mfball] now he's getting a lot of attention
    9. [mfball] he's a competitive candidate
   10. [mfball] I don't know a lot about O'Malley
   11. [mfball] nobody's been talking about him or interviewing him
   12. [mfball] I don't think he came off as a "sideshow" candidate in the debate
   13. [mfball] If he started getting more attention, I imagine he could probably pull numbers at least as good as the lowest of the Republicans that are still being talked about

TREES (pass 2)   (n) = point numbers it comes from, [inferred] = nobody said it

1             [mfball]  If O'Malley started getting more attention, he could probably pull polling numbers at least as good as the lowest of the Republicans still being talked about. (13)
1.1             (branch) O'Malley is a credible candidate hindered only by a lack of media coverage, which is known to boost candidates' viability.
1.1a              Some candidates' chances could be influenced greatly by the amount of media coverage they're getting. (4)
1.1a.1              (branch) Bernie Sanders became competitive only after he started getting media attention.
1.1a.1a               Initially, people were swearing up and down that Bernie didn't have a shot. (5)
1.1a.1a.1               (branch) He lacked airtime and name recognition.
1.1a.1a.1a                No one had ever heard of him. (6)
1.1a.1a.1b                Hillary was the only one getting airtime. (7)
1.1a.1a.1c                [link] His initial lack of airtime meant he had no name recognition, which caused people to assume he could not win. [inferred]
1.1a.1b               Now Bernie is getting a lot of attention. (8)
1.1a.1c               He is a competitive candidate. (9)
1.1a.1d               [link] The fact that Bernie became competitive once he received media attention shows that coverage strongly influences a candidate's chances. [inferred]
1.1b              O'Malley did alright in the debate and did not come off as a "sideshow" candidate. (2, 12)
1.1b.1              (branch) He performed credibly compared to others who struggled.
1.1b.1a               Chafee seemed like a trainwreck in the debate. (1)
1.1b.1b               [link] Contrasting with Chafee's disastrous performance highlights that O'Malley performed credibly. [inferred]
1.1c              Nobody's been talking about or interviewing O'Malley. (11)
1.1c.1              (branch) My own lack of familiarity with him is evidence of this.
1.1c.1a               I don't know a lot about O'Malley. (10)
1.1c.1b               [link] My lack of knowledge about O'Malley demonstrates that he is not currently receiving media coverage. [inferred]
1.1d              [link] Since O'Malley is a credible candidate currently held back by a lack of coverage, increasing his media attention would likely improve his polling numbers, just as it does for other candidates. [inferred]

SET ASIDE (pass 2 says these are not part of any argument: check it didn't drop real reasoning)
    3. You might be right about his chances at getting the nomination
         why: A concession to another person's point about O'Malley's chances at the nomination, rather than a claim the speaker is arguing for.
```

## Run 3b

```text
POINTS (pass 1)
    1. [mfball] Chafee seemed like a trainwreck in the debate
    2. [mfball] O'Malley did alright
    3. [mfball] You might be right about his chances at getting the nomination
    4. [mfball] some candidates' chances could be influenced greatly by the amount of media coverage they're getting
    5. [mfball] People were swearing up and down that Bernie didn't have a shot
    6. [mfball] no one had ever heard of him
    7. [mfball] Hillary was the only one getting airtime
    8. [mfball] now he's getting a lot of attention
    9. [mfball] he's a competitive candidate
   10. [mfball] I don't know a lot about O'Malley
   11. [mfball] nobody's been talking about him or interviewing him
   12. [mfball] I don't think he came off as a "sideshow" candidate in the debate
   13. [mfball] If he started getting more attention, I imagine he could probably pull numbers at least as good as the lowest of the Republicans that are still being talked about

TREES (pass 2)   (n) = point numbers it comes from, [inferred] = nobody said it

1             [mfball]  If O'Malley started getting more attention, he could probably pull numbers at least as good as the lowest of the Republicans that are still being talked about. (13)
1.1             (branch) O'Malley performed well enough in the debate to be taken seriously.
1.1a              O'Malley did alright in the debate. (2)
1.1a.1              (branch) O'Malley's performance was decent compared to other candidates.
1.1a.1a               Chafee seemed like a trainwreck in the debate. (1)
1.1a.1b               [link] O'Malley's performance is shown to be alright by contrast with Chafee's poor performance. [inferred]
1.1b              O'Malley did not come off as a "sideshow" candidate in the debate. (12)
1.1c              [link] Because he performed adequately, he has the baseline competence to gain support if given media attention. [inferred]
1.2             (branch) Media coverage can dramatically improve a candidate's chances.
1.2a              Some candidates' chances could be influenced greatly by the amount of media coverage they are getting. (4)
1.2a.1              (branch) The trajectory of Bernie Sanders proves that gaining media attention can make a previously unknown candidate competitive.
1.2a.1a               People were swearing up and down that Bernie Sanders didn't have a shot. (5)
1.2a.1b               No one had ever heard of Bernie Sanders. (6)
1.2a.1c               Hillary Clinton was the only one getting airtime. (7)
1.2a.1d               Now Bernie Sanders is getting a lot of attention. (8)
1.2a.1e               Bernie Sanders is now a competitive candidate. (9)
1.2a.1f               [link] The fact that Bernie became competitive once he received attention, after having no shot when Hillary had all the airtime, shows that media coverage dictates a candidate's chances. [inferred]
1.3             (branch) O'Malley currently lacks the media exposure needed to pull good numbers.
1.3a              Nobody has been talking about O'Malley or interviewing him. (11)
1.3b              The speaker does not know a lot about O'Malley. (10)
1.3c              [link] Since O'Malley's current lack of traction correlates with an absence of media coverage, increasing his exposure would likely improve his numbers. [inferred]

SET ASIDE (pass 2 says these are not part of any argument: check it didn't drop real reasoning)
    3. You might be right about his chances at getting the nomination
         why: Concession to a previous point about O'Malley's chances of getting the nomination, not part of the speaker's own argument.
```
