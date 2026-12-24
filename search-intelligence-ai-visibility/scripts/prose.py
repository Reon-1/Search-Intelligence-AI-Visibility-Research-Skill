"""Small helpers shared by the Word and PDF builders."""
import re
INLINE = re.compile(r"(\*\*.+?\*\*|\[[^\]]+\]\([^)\s]+\))")


def inline(text):
    """Yield (text, bold, link) for **bold** and [text](url)."""
    for part in INLINE.split(str(text)):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            yield part[2:-2], True, None
        elif part.startswith("[") and part.endswith(")") and "](" in part:
            t, u = part[1:-1].split("](", 1)
            yield t, False, u
        else:
            yield part, False, None


def handoff_prompt(c, opp, profile_name, website):
    """The Claude Code prompt for one page. Link work on other pages is a separate, approved step,
    so 'change no other page' and 'add incoming links' never contradict each other."""
    missing = [l for l in c.get("incoming_links", []) if l.get("status") == "missing"]
    act = "Update one existing page" if c.get("page_exists", True) else "Create one new page"
    s1 = "Step 1. " if missing else ""
    L = ["This task has two steps. Step 1 changes one page. Step 2 adds links on other pages, and you may start it only after I reply “add the links”."
         if missing else "This task changes one page only. It does not include adding links on other pages.",
         f"{s1}{act} in the codebase of {website}: {c['url']}",
         "Before you change anything, find the source file for this page and the components, layout and structured data it uses. Show me a short plan listing the files you will touch, and wait for my OK.",
         "Use only the approved copy for this page in the attached guide. Do not reword it or add facts, prices, statistics or claims. If something is missing or unclear, stop and ask me.",
         f"Title: {c['title']}", f"Meta description: {c['meta_description']}", f"H1: {c['h1']}"]
    if c.get("language"):
        L.append(f"The page language is “{c['language']}”. Keep every accent and special character, and do not translate the copy.")
    keep = [r["section"] for r in c.get("keep_replace_add", []) if r["action"].upper() == "KEEP"]
    if keep:
        L.append("Leave these parts as they are: " + "; ".join(keep) + ".")
    L += ["Follow the guide’s “Keep, replace, add” table. Reuse the site’s existing components and styles. Keep the URL, canonical tag, language tags, navigation, forms, tracking code and disclosures unless the table says otherwise.",
          ("In step 1, do" if missing else "Do") + " not change any other page, dependency or setting. If a component or data file you need to edit is shared with other pages, stop and ask me first. Work on a new branch.",
          ("When you finish step 1" if missing else "When you finish") + ", run the project’s existing build and tests. Check the page at 360 and 1280 pixels, check every link, and compare the text with the approved copy. Then show me the diff and list anything you could not verify."]
    if missing:
        t = "; ".join(f"on {l['page']}, with the link text “{l['text']}”" for l in missing)
        L.append(f"Step 2. Only after I reply “add the links”: add one link to {c['url']} {t}. Change nothing else on those pages. If a page already links there, leave it and tell me. If there is no natural place, or the change would affect other pages, stop and ask me. Show me this diff separately.")
    L.append("Do not deploy, merge, push to production or publish. I will review it and do that myself.")
    return L
