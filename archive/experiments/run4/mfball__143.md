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

## Run 4a

```text
POINTS (pass 1)
    1. [mfball] O'Malley did alright
    2. [mfball] You might be right about his chances at getting the nomination
    3. [mfball] some candidates' chances could be influenced greatly by the amount of media coverage they're getting
    4. [mfball] People were swearing up and down that Bernie didn't have a shot
    5. [mfball] no one had ever heard of him
    6. [mfball] Hillary was the only one getting airtime
    7. [mfball] now he's getting a lot of attention
    8. [mfball] he's a competitive candidate
    9. [mfball] nobody's been talking about him or interviewing him
   10. [mfball] I don't think he came off as a "sideshow" candidate in the debate
   11. [mfball] If he started getting more attention, I imagine he could probably pull numbers at least as good as the lowest of the Republicans that are still being talked about

TREES (pass 2)   (n) = point numbers it comes from, [inferred] = nobody said it

1             [mfball]  If Martin O'Malley started getting more attention, he could probably pull numbers at least as good as the lowest of the Republicans that are still being talked about. (11)
1.1             (branch) O'Malley has demonstrated debate competence but lacks media coverage, which has been shown to obscure a candidate's true viability.
1.1a              Some candidates' chances could be influenced greatly by the amount of media coverage they're getting. (3)
1.1a.1              (branch) Bernie Sanders went from having no chance due to lack of airtime to being competitive once he got attention.
1.1a.1a               People were swearing up and down that Bernie Sanders didn't have a shot. (4)
1.1a.1a.1               (branch) Sanders was completely unknown and overshadowed by Hillary Clinton's airtime.
1.1a.1a.1a                No one had ever heard of Bernie Sanders. (5)
1.1a.1a.1b                Hillary Clinton was the only one getting airtime. (6)
1.1a.1a.1c                [link] Being completely unknown while a rival gets all the airtime leads people to believe a candidate has no chance. [inferred]
1.1a.1b               Now Bernie Sanders is getting a lot of attention. (7)
1.1a.1c               Bernie Sanders is a competitive candidate. (8)
1.1a.1d               [link] The fact that Bernie Sanders went from being perceived as having no shot to being a competitive candidate once he received attention demonstrates that media coverage greatly impacts a candidate's chances. [inferred]
1.1b              Nobody has been talking about or interviewing Martin O'Malley. (9)
1.1c              Martin O'Malley did alright in the debate. (1)
1.1d              Martin O'Malley did not come off as a "sideshow" candidate in the debate. (10)
1.1e              [link] Because O'Malley performed decently and did not appear as a sideshow, his current low standing is due to the lack of media coverage he receives, meaning that getting more attention would logically improve his poll numbers. [inferred]

SET ASIDE (pass 2 says these are not part of any argument: check it didn't drop real reasoning)
    2. You might be right about his chances at getting the nomination
         why: A concession acknowledging the other person's point about O'Malley's chances of winning the nomination, which is not a premise for the speaker's own claim.
```

## Run 4b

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
1.1             (branch) O'Malley is a competent candidate currently lacking attention, and media coverage has a proven ability to significantly boost a candidate's chances.
1.1a              O'Malley did alright in the debate. (2)
1.1b              O'Malley didn't come off as a 'sideshow' candidate in the debate. (12)
1.1c              Nobody has been talking about or interviewing O'Malley. (11)
1.1c.1              (branch) The speaker's lack of knowledge indicates a general lack of coverage.
1.1c.1a               The speaker does not know a lot about O'Malley. (10)
1.1c.1b               [link] The speaker's lack of knowledge about O'Malley is indicative of the general lack of media coverage he receives. [inferred]
1.1d              Some candidates' chances can be influenced greatly by the amount of media coverage they are getting. (4)
1.1d.1              (branch) Bernie Sanders' trajectory shows the impact of media attention.
1.1d.1a               People were swearing up and down that Bernie Sanders didn't have a shot. (5)
1.1d.1b               No one had ever heard of Bernie Sanders. (6)
1.1d.1c               Hillary Clinton was the only one getting airtime. (7)
1.1d.1d               Now Bernie Sanders is getting a lot of attention. (8)
1.1d.1e               Bernie Sanders is a competitive candidate. (9)
1.1d.1f               [link] Bernie Sanders going from an unknown candidate with no airtime to a competitive candidate with lots of attention demonstrates that media coverage greatly influences chances. [inferred]
1.1e              [link] Since media coverage can significantly improve chances, and O'Malley is a decent candidate currently lacking attention, more coverage would likely boost his numbers. [inferred]

SET ASIDE (pass 2 says these are not part of any argument: check it didn't drop real reasoning)
    1. Chafee seemed like a trainwreck in the debate
         why: An observation about Chafee that is not offered as a reason for any argument.
    3. You might be right about his chances at getting the nomination
         why: A concession about O'Malley's overall chances of getting the nomination, not part of the argument.
```
