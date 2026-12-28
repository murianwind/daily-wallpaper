"""Constants shared across modules. Spot data lives in data/spots.json."""

from datetime import timedelta, timezone

KST = timezone(timedelta(hours=9))
SLOTS = ("day", "night")
# Which side of the sky the sun or moon is placed on (never the centre).
SKY_SIDES = ("left", "right")

# Hourly KMA forecast calendar kept up to date by the weather-calendar repository.
WEATHER_ICS_URL = "https://raw.githubusercontent.com/Murianwind/weather-calendar/main/weather.ics"

# FLUX.2 [klein] accepts 256-1920 per side. The whole wallpaper is painted by the model in one go,
# at the phone's aspect ratio (1179:2556 ~ 0.46), so sky and picture share one painting style.
GEN_WIDTH = 768
GEN_HEIGHT = 1664
# Fraction trimmed from every side of the generated image to drop any paper-edge border the model
# paints despite the prompt (measured: about 3-6% on the sides, so 7% leaves a safety margin).
EDGE_TRIM_RATIO = 0.07
# The lock-screen clock and the home-screen icons sit on the top part of the wallpaper, so that part
# is dimmed (TOP_DIM_RATIO of its brightness at the very top edge, fading to none at the band's
# bottom edge) to keep white iOS text readable.
TOP_DIM_BAND_RATIO = 0.30
TOP_DIM_RATIO = 0.7
# Where the model is asked to put things (fractions of the height), and how the result is judged:
# the detail (edge density) in the top band and in the bottom band must stay below
# MAX_IMBALANCE times the detail in the middle band, where the subject belongs. The top band is the
# sky; the bottom band is hidden by the lock-screen widgets and the dock. The bands are fractions of
# the finished screen: the edges are trimmed off before the picture is judged. It is not scaled to
# the screen, which would weaken all edge levels and shift what MIN_MIDDLE_DETAIL means.
COMPOSITION_TOP_END = 0.25
COMPOSITION_MIDDLE = (0.35, 0.70)
COMPOSITION_BOTTOM_START = 0.78
MAX_IMBALANCE = 0.5
# A nearly flat middle band must not turn the ratio into noise (edge levels, 0-255).
MIN_MIDDLE_DETAIL = 1.0
# Gaussian blur radius applied before measuring edges (composition and moon spot), so paper grain
# does not count as detail.
EDGE_BLUR_RADIUS = 2
# Generations per wallpaper when the composition is off; the least unbalanced one is used.
COMPOSITION_ATTEMPTS = 3
# iOS picks white text on dark wallpapers, so the picture's mean brightness (0-255) is capped here.
# Measured on the author's iPhone: a wallpaper averaging ~120 kept white text, ~165 turned it dark.
MAX_MEAN_BRIGHTNESS = 120
# Darkening lifts black to this level instead of crushing it, so dark ink detail stays readable.
MIN_BLACK_LEVEL = 24
# The moon is painted by us (image models draw moon phases unreliably), in a calm patch of the sky
# the model painted: candidate centers are fractions of the screen size, on the left or right and
# never at the centre, and clear of the lock-screen clock (about 9-13% of the height). The calmest
# candidate wins; the order listed here only breaks exact ties. A candidate is calm when the mean
# edge strength (0-255) in a square window around it, MOON_WINDOW_RADIUS_RATIO moon radii to each
# side, is at most MOON_MAX_DETAIL, and the window is not darker than MOON_MIN_BRIGHTNESS_RATIO of
# the sky (median of the brighter half of the candidate windows; a flat dark silhouette is quiet
# too, but it is not sky). Detail is measured after the top dimming but before the tone
# compression, whose contrast loss depends on how bright the picture is. Measured on generated
# winter pictures after both steps, three by day and two by night: open sky 1.0-1.8, horizon haze
# and cloud edges 2.0-2.4, cliffs 2.3-4.8; windows on cliffs had 0.45-0.75 of the brightness of
# the open sky. Known limit: if clear sky covers only a few candidates (a mountain fills almost
# all of the upper third), the sky's brightness reference falls to the mountain's and a texture-less
# mountain can pass; this is rare, and taking a brighter reference would let fog on several windows
# push real sky out instead.
MOON_RADIUS_RATIO = 0.045
MOON_SPOT_X_RATIOS = {"left": (0.3, 0.2), "right": (0.7, 0.8)}
MOON_SPOT_Y_RATIOS = (0.24, 0.30, 0.18, 0.34)
MOON_WINDOW_RADIUS_RATIO = 2.0
MOON_MAX_DETAIL = 2.0
MOON_MIN_BRIGHTNESS_RATIO = 0.6
MOON_LEVEL = 235
# Clouds hide the moon. The sky level is the MOON_SKY_PERCENTILE brightness within the window used
# for choosing the spot; the picture is blurred first (MOON_CLOUD_BLUR_RATIO of the moon radius) so
# paper grain is not mistaken for cloud. Parts brighter than the sky by more than
# MOON_CLOUD_TOLERANCE count as cloud, and the moon fades out over the next MOON_CLOUD_RANGE gray
# levels. Limit: a cloud covering more than the remaining share (about 75%) of the window evenly
# is indistinguishable from bright sky and does not hide the moon. The opposite also happens: if
# more than about a quarter of the window is much darker than the rest (a mountain foot or ink wash
# at its edge), clear sky next to it reads as cloud and the moon fades. Measured on real pictures'
# calm windows the moon stayed fully visible, so the percentile is kept as is.
MOON_SKY_PERCENTILE = 0.25
MOON_CLOUD_TOLERANCE = 10
MOON_CLOUD_RANGE = 60
MOON_CLOUD_BLUR_RATIO = 0.15
# Weather in which the night moon can be seen (anything else hides it behind clouds, rain or fog).
# Rain and snow are painted over the whole wallpaper after the tone compression, as added brightness
# (0-255): thin slanted streaks for rain (and thunderstorms), soft dots for snow.
RAIN_STREAKS = 900
RAIN_LEVEL = 100
SNOW_FLAKES = 450
SNOW_LEVEL = 170
MOON_VISIBLE_CONDITIONS = ("clear", "partly_cloudy", "unknown")
# iPhone 15 Pro screen size in pixels.
WALLPAPER_WIDTH = 1179
WALLPAPER_HEIGHT = 2556

DEFAULT_MODEL = "@cf/black-forest-labs/flux-2-klein-4b"
# Waits (seconds) before each new try at reading the deployed spot history after a passing failure.
HISTORY_RETRY_DELAYS = (2, 5)
# Total tries per image, kept small so retries stay inside the free daily allowance.
MAX_ATTEMPTS = 3
