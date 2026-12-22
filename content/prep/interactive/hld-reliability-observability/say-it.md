This question comes at the end of almost every design round. Interviewers want **numbers** and **names of things**, and not "we monitor it".

You've met most of the pieces already:

| Piece | What it does | Where you've met it |
| --- | --- | --- |
| Time limit | a slow service doesn't make you slow | payments |
| Try again, with a random pause | small hiccups go away | payments |
| Key for each payment | trying again does no harm | payments |
| Circuit breaker | stops calling a broken service for a while | payments |
| Turning people away early | too much work doesn't stop all work | limits at the gateway |
| Leaving things out | the page opens without tips | this lesson |

One thing goes wrong again and again: **trying again on every floor**. If each of three services in a row tries three times, then the last one gets 3 × 3 × 3 = **27** calls, just when it's already on its knees. So only one place in the chain tries again.
