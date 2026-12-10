## Weather service and your own sensors

The first step of the wizard has a **weather entity** (any weather service in Home Assistant, for example Met.no) and some optional sensors. You can mix them: the sensors give the values of *now* measured at your home, the weather entity gives the *forecasts*, which a sensor can't give.

| Data | Comes from | Used for |
| --- | --- | --- |
| Temperature now | Outdoor temperature sensor, otherwise the weather entity | Formula (`temperature`), AI, frost now, "only when it's hot" |
| Humidity now | Outdoor humidity sensor, otherwise the weather entity | Formula (`humidity`), AI |
| Raining now | Rain sensor, otherwise the weather entity | Rain block |
| Wind now | Wind sensor, otherwise the weather entity | Wind block |
| Rain expected, frost expected, expected high, next 12 hours | Weather entity (hourly forecast) | Rain-expected block, frost block, second start, AI |

If a sensor stops answering, its value is taken from the weather entity; if that is missing too, the check that needs it is skipped and watering goes ahead.
