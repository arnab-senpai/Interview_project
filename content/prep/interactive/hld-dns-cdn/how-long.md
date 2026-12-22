Your edge works. Now somebody has to say how long a copy may stay. Two people want different things:

- **The operations team** wants long times. Thali's customers load about 12 terabytes of photos a day, and Mumbai shouldn't serve them all.
- **Marketing** has a new photo of the biryani and wants everyone to see it **now**.

A short time makes marketing happy and Mumbai busy. A long time does the opposite. It looks as if you have to choose a number in the middle.

You don't. There are two more switches.

- **The name.** The app doesn't know the photo's name by heart. It reads it from the menu, and the menu is kept for only one minute.
- **The shield.** Thali's CDN has about 40 locations in India. If each of them misses, each of them asks Mumbai. A shield is one shared cache in between.

The numbers beside this text come from a simple model: 200,000 photos, 40 locations, and requests spread evenly. Real traffic is less even, but the direction is the same.
