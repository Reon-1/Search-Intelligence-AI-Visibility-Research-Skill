"""What every provider looks like. To add one, create a file in this folder that defines PROVIDER.
Nothing else has to change: the registry finds it, and setup, routing and reports pick it up."""


class Provider:
    id = ""                 # short name used in commands and stored with every record
    name = ""               # name people see
    kind = "connector"      # native: this skill calls its API | connector: Claude uses a connected tool | file | web
    evidence = "estimate"   # measured | estimate | observed. What its figures are, whatever they look like
    env = ()                # credentials, all required
    enabled_flag = None     # setting that must be true before this provider is used
    paid = "free"           # free | paid | plan (uses an allowance the person already has)
    capabilities = {}       # task: "working" | "planned: reason"
    setup = ""              # one line on how to connect it
    docs = ""

    def status(self, client=None, connected=()):
        """(state, detail). States: ready, needs_connection, needs_credentials, disabled, always."""
        import credentials as cr
        if self.id in connected:
            return "ready", "connected in this session"
        if self.kind in ("file", "web"):
            return "always", "no account needed"
        if self.kind == "connector":
            return "needs_connection", self.setup
        if self.enabled_flag and not cr.flag(self.enabled_flag, client):
            return "disabled", f"{self.enabled_flag} isn't true"
        if self.env:
            f = cr.find(self.env, client)
            if not f:
                return "needs_credentials", "missing " + ", ".join(cr.missing(self.env, client))
            return "ready", f"credentials from {f.source}, not tested yet"
        return "needs_credentials", self.setup
