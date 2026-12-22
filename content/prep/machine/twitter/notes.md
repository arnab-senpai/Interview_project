**The order comes from a number, not from the time.** Two posts can share a second. A counter that goes up by one gives every post its place, and nothing has to break ties.

**The timeline is a merge.** Each person's posts are already in order. `heapq.merge` holds one post per person and always takes the newest. For 10 posts from 500 people it reads about 510 posts, not 500,000. In an interview, say this cost before you are asked.

**A dict keeps each person's posts.** Python dicts remember the order of insertion, `reversed` walks them from the newest, and a delete takes one step. With a list, a delete has to search.

**Likes are a set of people.** The count is its size. So a second like changes nothing without any `if`.

**Pages remember the last post, not a position.** `next` is the number of the last post shown, and the next page takes smaller numbers. New posts have larger numbers, so they cannot push anything. A deleted post does not matter either, because the comparison needs only the number. A position such as "skip 10" breaks in both cases.

**What this leaves out.** Page 50 still walks through the first 49. A real system keeps an index and jumps to the number. For somebody with a million followers, it also stores ready-made timelines.
