from flask import Flask, render_template_string, request
from routing import edges, geographic, graph, points

app = Flask(__name__)


@app.post("/v1/route")
def route():
    try:
        data = request.get_json()
        return (geographic if data.pop("range_only", False) else graph).route(**data)
    except KeyError:
        return {"error": "unknown airport"}, 404
    except (TypeError, AttributeError, ValueError):
        return {"error": "invalid constraints"}, 400


@app.get("/")
def home():
    results = {
        a: graph.route("A", "D", algorithm=a, closed=request.args.getlist("closed"))
        for a in ["greedy", "dijkstra", "astar"]
    }
    return render_template_string(
        """<body style="font:20px system-ui;background:#102637;color:white;margin:5%">
<h1>RouteX · synthetic links</h1><a style="color:cyan" href="/">Reset</a> · <a style="color:cyan" href="/?closed=E">Close E</a>
<svg viewBox="-1 -4 10 8" width="55%">{% for a,b,f in edges %}<line x1="{{p[a][1]}}" y1="{{p[a][0]}}" x2="{{p[b][1]}}" y2="{{p[b][0]}}" stroke="{{'tomato' if (a,b) in results.dijkstra.rejected else 'turquoise'}}" stroke-width=".06"/>{% endfor %}{% for k,(y,x) in p.items() %}<text x="{{x}}" y="{{y}}" font-size=".5" fill="white">{{k}}</text>{% endfor %}</svg>
<table cellpadding="10"><tr><th>Search<th>Path<th>km<th>Stops<th>Expanded{% for k,v in results.items() %}<tr><td>{{k}}<td>{{v.error or v.itinerary|join(' → ')}}<td>{{v.distance|default(0)|round(2)}}<td>{{v.stops}}<td>{{v.expanded}}{% endfor %}</table>""",
        **locals(),
        p=points,
        edges=edges,
    )


if __name__ == "__main__":
    app.run()
