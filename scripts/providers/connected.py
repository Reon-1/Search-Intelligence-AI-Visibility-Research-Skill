"""Sources that Claude reaches through a connected tool, a file or the public web.
Their results enter the dataset through import_data.py or 'fetch.py records', with a source note."""
from .base import Provider


def make(**k):
    return type(k["id"], (Provider,), k)()


PROVIDERS = [
    make(id="ubersuggest", name="Ubersuggest", kind="connector", evidence="estimate", paid="plan", docs="https://ubersuggest-mcp.neilpatelapi.com/docs",
         setup="connect Ubersuggest in your connector settings. It signs you in; there is no key to paste",
         capabilities={k: "working" for k in ("search_volume", "keyword_difficulty", "keyword_ideas", "competitors", "content_gaps", "backlinks", "ai_citations")}),
    make(id="composio", name="Composio", kind="connector", evidence="estimate", paid="plan", docs="https://docs.composio.dev",
         setup="connect Composio, then connect the accounts you want to use inside it. It carries other sources: label the data with the real one",
         capabilities={"connector": "working"}),
    make(id="gbp", name="Google Business Profile", kind="connector", evidence="measured", paid="free", docs="https://developers.google.com/my-business/content/prereqs",
         setup="use a connector that offers it, or export the performance report. Google must approve each project before it can use the API directly",
         capabilities={"business_profile": "working", "listings": "working", "local_pack": "planned: the profile shows its own views, not map rankings"}),
    make(id="mcp", name="Other connected tools (MCP)", kind="connector", evidence="estimate", paid="plan", setup="any connector you add in your settings", capabilities={"connector": "working"}),
    make(id="manual", name="CSV and Excel files", kind="file", evidence="measured", setup="put files in the client's inputs folder", capabilities={"import": "working"}),
    make(id="web", name="Public web pages", kind="web", evidence="observed", setup="nothing to set up", capabilities={k: "working" for k in ("implementation", "serp", "competitors", "ai_citations", "questions", "technical", "listings")}),
]
