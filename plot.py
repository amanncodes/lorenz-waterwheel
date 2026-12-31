"""Write a static 3D plot of the butterfly to butterfly.html."""
import json

from sim.lorenz import START, simulate

PAGE = """<!doctype html>
<meta charset="utf-8">
<title>Waterwheel butterfly</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<div id="plot" style="height:90vh"></div>
<script>
Plotly.newPlot("plot", [{type: "scatter3d", mode: "lines", x: %s, y: %s, z: %s}]);
</script>
"""


def main():
    states = simulate(START, 8000)
    columns = [json.dumps(states[:, i].round(3).tolist()) for i in range(3)]
    with open("butterfly.html", "w", encoding="utf-8") as fh:
        fh.write(PAGE % tuple(columns))
    print("Wrote butterfly.html - open it in your browser.")


if __name__ == "__main__":
    main()
