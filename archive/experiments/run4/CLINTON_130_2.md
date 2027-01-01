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

## Run 4a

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

1             [CLINTON]  We must address the systemic racism in our criminal justice system. (2)
1.1             (branch) African-American men are disproportionately targeted.
1.1a              If you are a young African-American man and you do the same thing as a young white man, you are more likely to be arrested, charged, convicted, and incarcerated. (1)
1.1b              [link] This unjust racial disparity demonstrates systemic racism that needs to be addressed. [inferred]

2             [opponents]  → attacks 1  We should simply rely on a 'law and order' approach to criminal justice. [inferred]
                relevance: If strict 'law and order' is sufficient, there is no need to address systemic racism or reform the system. [inferred]

3             [CLINTON]  → attacks 2  We cannot just say law and order. (3)
                relevance: Denies the opponents' view that a strict 'law and order' approach is an adequate solution. [inferred]

4             [CLINTON]  We have to come forward with a plan that is going to divert people from the criminal justice system. (4)

5             [CLINTON]  We must deal with mandatory minimum sentences. (5)
5.1             (branch) Mandatory minimums result in disproportionately harsh punishments.
5.1a              Mandatory minimum sentences have put too many people away for too long for doing too little. (5)
5.1b              [link] Sentences that are excessively harsh for minor offenses need to be reformed. [inferred]

6             [CLINTON]  We need to have more second chance programs. (6)

7             [CLINTON]  I want to see private prisons ended in the state system. (8)
7.1             (branch) Prisons should not be run for profit.
7.1a              You shouldn't have a profit motivation to fill prison cells with young Americans. (9)
7.1b              [link] State systems should end private prisons because they rely on an unethical profit motive to incarcerate people. [inferred]
7.2             (branch) Following the federal example.
7.2a              We are ending private prisons in the federal system. (7)
7.2b              [link] State systems should follow the positive precedent set by the federal government in ending private prisons. [inferred]

8             [CLINTON]  Commonsense gun safety measures would assist us. (10)
8.1             (branch) Police are outgunned by military-style weapons on the streets.
8.1a              We currently have too many military-style weapons on the streets. (11)
8.1b              In a lot of places, our police are outgunned. (13)
8.1c              [link] Gun safety measures are needed to remove military-style weapons and protect law enforcement from being outgunned. [inferred]

9             [CLINTON]  We need comprehensive background checks. (14)
9.1             (branch) Background checks prevent dangerous people from getting guns.
9.1a              We need to keep guns out of the hands of those who will do harm. (15)
9.1b              [link] Comprehensive background checks are an effective mechanism to ensure guns stay out of the hands of dangerous individuals. [inferred]

10            [CLINTON]  We finally need to pass a prohibition on anyone who's on the terrorist watch list from being able to buy a gun in our country. (16)
10.1            (branch) People too dangerous to fly are too dangerous to have guns.
10.1a             If you are too dangerous to fly, you are too dangerous to buy a gun. (17)
10.1b             [link] The terrorist watch list identifies individuals who are too dangerous to fly, so it should logically be used to prohibit them from buying guns. [inferred]

11            [CLINTON]  We ought to pass these measures in a bipartisan way. (18)

SET ASIDE (pass 2 says these are not part of any argument: check it didn't drop real reasoning)
   12. this is something Donald has supported, along with the gun lobby
         why: This is a redundant repetition of an interjection from point 11, serving as a political attack rather than a premise for the argument.
```

## Run 4b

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

1             [CLINTON]  We must address the systemic racism in our criminal justice system. (2)
1.1             (branch) Unequal treatment across races proves there is systemic racism.
1.1a              It is a fact that if you're a young African-American man and you do the same thing as a young white man, you are more likely to be arrested, charged, convicted, and incarcerated. (1)
1.1b              [link] The fact that African-Americans face disproportionate punishment for the same actions is evidence of systemic racism that needs addressing. [inferred]

2             [CLINTON]  We cannot just say 'law and order'; we must come forward with a plan to divert people from the criminal justice system, deal with mandatory minimum sentences, and have more second chance programs. (3, 4, 5, 6)
2.1             (branch) Mandatory minimums cause excessive and unjust punishment.
2.1a              Mandatory minimum sentences have put too many people away for too long for doing too little. (5)
2.1b              [link] We should reform policies like mandatory minimums that result in excessive incarceration for minor offenses. [inferred]

3             [CLINTON]  We should end private prisons in the state system. (8)
3.1             (branch) The federal government is setting a precedent by ending them.
3.1a              We are already ending private prisons in the federal system, which is a positive step. (7)
3.1b              [link] The state system should follow the federal system's positive example of ending private prisons. [inferred]
3.2             (branch) Profit motivation has no place in imprisonment.
3.2a              You shouldn't have a profit motivation to fill prison cells with young Americans. (9)
3.2b              [link] Because it is wrong to have a profit motive for imprisonment, state private prisons should be abolished. [inferred]

4             [CLINTON]  We should implement commonsense gun safety measures in a bipartisan way. (10, 18)
4.1             (branch) We need to address the overabundance of military-style weapons.
4.1a              Right now, we have too many military-style weapons on the streets, a situation supported by Donald Trump and the gun lobby. (11, 12)
4.1a.1              (branch) Police are outgunned by these weapons.
4.1a.1a               In a lot of places, our police are outgunned. (13)
4.1a.1b               [link] The fact that police are outgunned demonstrates that there are too many military-style weapons on the streets. [inferred]
4.1b              [link] Addressing the overabundance of military-style weapons on the streets is a necessary commonsense gun safety measure. [inferred]
4.2             (branch) We must enact measures to keep guns away from dangerous people.
4.2a              We need comprehensive background checks. (14)
4.2b              We need to keep guns out of the hands of those who will do harm. (15)
4.2c              We need to pass a prohibition on anyone on the terrorist watch list from being able to buy a gun. (16)
4.2c.1              (branch) Being too dangerous to fly means being too dangerous to buy a gun.
4.2c.1a               If you're too dangerous to fly, you are too dangerous to buy a gun. (17)
4.2c.1b               [link] The principle that terror suspects are too dangerous to fly applies equally to buying guns, justifying the prohibition. [inferred]
4.2d              [link] Commonsense gun safety measures like background checks and watch list prohibitions are required to achieve the goal of keeping guns away from dangerous individuals. [inferred]

```
