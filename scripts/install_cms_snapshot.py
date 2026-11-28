import hashlib, io, json, pathlib, re, urllib.request, zipfile
URL = "https://drive.google.com/uc?export=download&id=19bJyu93J1eLo1ytzeuMLGtDMsKe7G1gu"
SHA = "b42ddc9279ee053f58e793524431481cf3271fedd9e5408ee92b42d7be1a1fc0"
with urllib.request.urlopen(URL, timeout=90) as response:
    raw = response.read(5000000)
if hashlib.sha256(raw).hexdigest() != SHA:
    raise SystemExit("CMS archive checksum mismatch; refusing deployment")
with zipfile.ZipFile(io.BytesIO(raw)) as archive:
    names = archive.namelist()
    if len(names) != 892 or len(set(names)) != 892 or any(not re.fullmatch(r"public/assets/cms/(?:manifest|[0-9]{3})\.json", n) for n in names):
        raise SystemExit("Unexpected CMS archive layout")
    manifest = json.loads(archive.read("public/assets/cms/manifest.json"))
    if set(names) != {"public/assets/cms/manifest.json"} | {"public/assets/cms/"+p+".json" for p in manifest["prefixes"]}:
        raise SystemExit("CMS manifest mismatch")
    counts = dict.fromkeys(("hospitals","nursingHomes","medicalEquipment"),0)
    for prefix in manifest["prefixes"]:
        for code, row in json.loads(archive.read("public/assets/cms/"+prefix+".json")).items():
            if not re.fullmatch(prefix+r"[0-9]{2}",code):
                raise SystemExit("Invalid ZIP")
            for category in counts:
                if not isinstance(row.get(category, []),list): raise SystemExit("Invalid provider list")
                counts[category] += len(row.get(category, []))
    if counts != manifest["counts"] or sum(counts.values()) != 76888:
        raise SystemExit("CMS record count mismatch")
    for name in names:
        path = pathlib.Path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(archive.read(name))
print("Validated CMS snapshot:", counts)
