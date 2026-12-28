"""The yellow band with the knocked-over crown, name and address, at the foot of every chart image and card drawn with matplotlib."""
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle
SUN, INK, MUTE, RULE, RED, GREEN, BLUE = '#F6B801', '#15171A', '#5C626B', '#D9DCE1', '#B42318', '#0F7953', '#2556D6'
def band(fig, serif, sans, h=78, address='kakistocrat.pages.dev', left=.05):
    W, H = fig.get_size_inches() * fig.dpi; k = 36 / 660; x0, y0 = left * W, h / 2 + 18; q = lambda x, y: (x0 + (x - 226) * k, y0 - (y - 170) * k)
    ax = fig.add_axes([0, 0, 1, h / H], facecolor=SUN); ax.set_xlim(0, W); ax.set_ylim(0, h); ax.set_xticks([]); ax.set_yticks([]); [s.set_visible(False) for s in ax.spines.values()]
    (a, b), (c, d) = q(226, 778), q(366, 222); ax.add_patch(Rectangle((a, b), c - a, d - b, color=INK)); ax.add_patch(Polygon([q(432, 412), q(690, 262), q(576, 500), q(690, 738), q(432, 588)], closed=True, fc=INK, ec=INK, lw=1.4, joinstyle='round'))
    for y in (236, 764): ax.add_patch(Circle(q(752, y), 56 * k, color='#DE2A22'))
    ax.text(x0 + 46, h / 2, 'The Kakistocrat', family=serif, size=22, color=INK, va='center'); ax.text(W - left * W, h / 2, address, family=sans, size=14, weight=600, color=INK, va='center', ha='right')
