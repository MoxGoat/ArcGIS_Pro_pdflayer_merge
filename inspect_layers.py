"""Inspect the OCG (layer) structure of the source PDFs."""

import os
import pikepdf

data_dir = os.path.join(os.path.dirname(__file__), "data")

for filename in ["Layout_merge_1.pdf", "Layout_merge_2.pdf"]:
    path = os.path.join(data_dir, filename)
    pdf = pikepdf.open(path)
    ocprops = pdf.Root.get("/OCProperties")

    print(f"\n=== {filename} ===")
    if not ocprops:
        print("  No OCProperties found")
        continue

    print(f"  /OCGs count: {len(ocprops.get('/OCGs', []))}")
    for i, ocg in enumerate(ocprops.get("/OCGs", [])):
        print(f"    [{i}] Name: {ocg.get('/Name')}")

    d = ocprops.get("/D", {})
    print(f"\n  /D keys: {list(d.keys()) if hasattr(d, 'keys') else 'N/A'}")

    if "/Order" in d:
        print("  /D/Order structure:")
        def print_order(items, indent=4):
            for item in items:
                if isinstance(item, pikepdf.Array):
                    print(" " * indent + "[Array]")
                    print_order(item, indent + 4)
                elif isinstance(item, pikepdf.Dictionary):
                    print(" " * indent + f"OCG: {item.get('/Name', '???')}")
                else:
                    print(" " * indent + f"Other: {item}")
        print_order(d["/Order"])

    if "/ON" in d:
        print(f"  /D/ON count: {len(d['/ON'])}")
        for ocg in d["/ON"]:
            print(f"    ON: {ocg.get('/Name', '???')}")

    pdf.close()
