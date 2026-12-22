Now play the evening again. At 7:55 the fifth server comes, and it's empty.

On a normal evening 97 of 100 menus come from the cache. The database gets the other 3, and it can take about **eight times** that. More than that, and it falls over.

There's a second problem that evening: the famous chef's menu is **a fifth of all requests**. A ring doesn't know that. It gives each server about the same number of menus, and not the same number of visitors.

So you may keep the hottest menus on **two** servers: the first two you meet clockwise. Every app server can work out the same two by itself, and takes one of them at random.

- The database must survive the minute after 7:55.
- And the busiest cache server should have at most 1.4 times the average.
