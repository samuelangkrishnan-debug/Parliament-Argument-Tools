# CLINTON_130_2

## Input

```text
CLINTON: "it's just a fact that if you're a young African-American man and you do the same thing as a young white man, you are more likely to be arrested, charged, convicted, and incarcerated
we've got to address the systemic racism in our criminal justice system
We cannot just say law and order
we have to come forward with a plan that is going to divert people from the criminal justice system
deal with mandatory minimum sentences, which have put too many people away for too long for doing too little
We need to have more second chance programs
I'm glad that we're ending private prisons in the federal system
I want to see them ended in the state system
You shouldn't have a profit motivation to fill prison cells with young Americans
here are some positive ways we can work on this
I believe strongly that commonsense gun safety measures would assist us
Right now—and this is something Donald has supported, along with the gun lobby—right now, we've got too many military- style weapons on the streets
this is something Donald has supported, along with the gun lobby
In a lot of places, our police are outgunned
We need comprehensive background checks
we need to keep guns out of the hands of those who will do harm
we finally need to pass a prohibition on anyone who's on the terrorist watch list from being able to buy a gun in our country
If you're too dangerous to fly, you are too dangerous to buy a gun
there are things we can do
we ought to do it in a bipartisan way"
```

## Run 3a

```text
POINTS (pass 1)
    1. [CLINTON] it's just a fact that if you're a young African-American man and you do the same thing as a young white man, you are more likely to be arrested, charged, convicted, and incarcerated
    2. [CLINTON] we've got to address the systemic racism in our criminal justice system
    3. [CLINTON] We cannot just say law and order
    4. [CLINTON] we have to come forward with a plan that is going to divert people from the criminal justice system
    5. [CLINTON] deal with mandatory minimum sentences, which have put too many people away for too long for doing too little
    6. [CLINTON] We need to have more second chance programs
    7. [CLINTON] I'm glad that we're ending private prisons in the federal system
    8. [CLINTON] I want to see them ended in the state system
    9. [CLINTON] You shouldn't have a profit motivation to fill prison cells with young Americans
   10. [CLINTON] I believe strongly that commonsense gun safety measures would assist us
   11. [CLINTON] Right now—and this is something Donald has supported, along with the gun lobby—right now, we've got too many military- style weapons on the streets
   12. [CLINTON] this is something Donald has supported, along with the gun lobby
   13. [CLINTON] In a lot of places, our police are outgunned
   14. [CLINTON] We need comprehensive background checks
   15. [CLINTON] we need to keep guns out of the hands of those who will do harm
   16. [CLINTON] we finally need to pass a prohibition on anyone who's on the terrorist watch list from being able to buy a gun in our country
   17. [CLINTON] If you're too dangerous to fly, you are too dangerous to buy a gun
   18. [CLINTON] we ought to do it in a bipartisan way

TREES (pass 2)   (n) = point numbers it comes from, [inferred] = nobody said it

1             [CLINTON]  We have got to address the systemic racism in our criminal justice system. (2)
1.1             (branch) There are racial disparities in arrests and incarcerations.
1.1a              If you are a young African-American man and you do the same thing as a young white man, you are more likely to be arrested, charged, convicted, and incarcerated. (1)
1.1b              [link] This unequal treatment demonstrates systemic racism that needs to be addressed. [inferred]

2             [CLINTON]  Instead of just saying 'law and order', we must come forward with a plan to divert people from the criminal justice system. (3, 4)
2.1             (branch) Mandatory minimums are unjustly harsh.
2.1a              We need to deal with mandatory minimum sentences, which have put too many people away for too long for doing too little. (5)
2.2             (branch) We need rehabilitation.
2.2a              We need to have more second chance programs. (6)

3             [CLINTON]  I am glad we are ending private prisons in the federal system, and I want to see them ended in the state system as well. (7, 8)
3.1             (branch) Incarceration should not be for profit.
3.1a              You shouldn't have a profit motivation to fill prison cells with young Americans. (9)
3.1b              [link] Ending private prisons eliminates this harmful profit motivation. [inferred]

4             [CLINTON]  Commonsense gun safety measures would assist us. (10)
4.1             (branch) Police are endangered by military-style weapons on the street.
4.1a              Right now we have too many military-style weapons on the streets. (11)
4.1a.1              (branch) This is backed by opponents.
4.1a.1a               This proliferation of military-style weapons is something Donald Trump has supported, along with the gun lobby. (12)
4.1b              Because of these weapons, our police are outgunned in a lot of places. (13)
4.1c              [link] Gun safety measures are needed to remove these weapons and protect law enforcement. [inferred]
4.2             (branch) We need to mandate background checks.
4.2a              We need comprehensive background checks. (14)
4.2a.1              (branch) We must prevent harmful people from accessing guns.
4.2a.1a               We need to keep guns out of the hands of those who will do harm. (15)
4.2a.1b               [link] Comprehensive background checks are the effective safety measure to keep guns away from harmful people. [inferred]
4.3             (branch) We must close the terrorist loophole.
4.3a              We finally need to pass a prohibition on anyone who's on the terrorist watch list from being able to buy a gun in our country. (16)
4.3a.1              (branch) Being too dangerous to fly means being too dangerous for guns.
4.3a.1a               If you are too dangerous to fly, you are too dangerous to buy a gun. (17)

5             [CLINTON]  We ought to pass these measures in a bipartisan way. (18)

```

## Run 3b

```text
POINTS (pass 1)
    1. [CLINTON] it's just a fact that if you're a young African-American man and you do the same thing as a young white man, you are more likely to be arrested, charged, convicted, and incarcerated
    2. [CLINTON] we've got to address the systemic racism in our criminal justice system
    3. [CLINTON] We cannot just say law and order
    4. [CLINTON] we have to come forward with a plan that is going to divert people from the criminal justice system
    5. [CLINTON] deal with mandatory minimum sentences, which have put too many people away for too long for doing too little
    6. [CLINTON] We need to have more second chance programs
    7. [CLINTON] I'm glad that we're ending private prisons in the federal system
    8. [CLINTON] I want to see them ended in the state system
    9. [CLINTON] You shouldn't have a profit motivation to fill prison cells with young Americans
   10. [CLINTON] I believe strongly that commonsense gun safety measures would assist us
   11. [CLINTON] Right now—and this is something Donald has supported, along with the gun lobby—right now, we've got too many military- style weapons on the streets
   12. [CLINTON] this is something Donald has supported, along with the gun lobby
   13. [CLINTON] In a lot of places, our police are outgunned
   14. [CLINTON] We need comprehensive background checks
   15. [CLINTON] we need to keep guns out of the hands of those who will do harm
   16. [CLINTON] we finally need to pass a prohibition on anyone who's on the terrorist watch list from being able to buy a gun in our country
   17. [CLINTON] If you're too dangerous to fly, you are too dangerous to buy a gun
   18. [CLINTON] we ought to do it in a bipartisan way

TREES (pass 2)   (n) = point numbers it comes from, [inferred] = nobody said it

1             [CLINTON]  We have got to address the systemic racism in our criminal justice system. (2)
1.1             (branch) There is clear evidence of racial disparity in the justice system.
1.1a              If you are a young African-American man and you do the same thing as a young white man, you are more likely to be arrested, charged, convicted, and incarcerated. (1)
1.2             (branch) Addressing this requires comprehensive reform, not just tough talk.
1.2a              We cannot just say law and order. (3)
1.2b              We have to come forward with a plan that is going to divert people from the criminal justice system. (4)
1.2c              We need to deal with mandatory minimum sentences, which have put too many people away for too long for doing too little. (5)
1.2d              We need to have more second chance programs. (6)

2             [CLINTON]  I want to see private prisons ended in the state system. (8)
2.1             (branch) The federal system is already ending private prisons.
2.1a              We are ending private prisons in the federal system. (7)
2.2             (branch) Prisons should not be run for profit.
2.2a              You shouldn't have a profit motivation to fill prison cells with young Americans. (9)

3             [CLINTON]  Commonsense gun safety measures would assist us. (10)
3.1             (branch) We must address the prevalence of military-style weapons.
3.1a              We have got too many military-style weapons on the streets. (11)
3.1a.1              (branch) These weapons leave police outgunned.
3.1a.1a               In a lot of places, our police are outgunned because of military-style weapons. (13)
3.1a.2              (branch) Donald Trump supports this dangerous status quo.
3.1a.2a               Donald Trump has supported having military-style weapons on the streets, along with the gun lobby. (12)
3.2             (branch) Background checks are needed to prevent harm.
3.2a              We need comprehensive background checks. (14)
3.2a.1              (branch) Background checks keep guns away from dangerous individuals.
3.2a.1a               We need to keep guns out of the hands of those who will do harm. (15)
3.3             (branch) Terror suspects should not be able to buy guns.
3.3a              We need to pass a prohibition on anyone who is on the terrorist watch list from being able to buy a gun in our country. (16)
3.3a.1              (branch) People too dangerous to fly shouldn't have guns.
3.3a.1a               If you are too dangerous to fly, you are too dangerous to buy a gun. (17)
3.4             (branch) The approach to gun safety should be bipartisan.
3.4a              We ought to enact these measures in a bipartisan way. (18)

```
