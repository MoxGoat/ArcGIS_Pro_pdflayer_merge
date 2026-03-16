"""Merge any number of layered PDF maps into a single PDF, preserving layers (OCGs).

Each source PDF's layers are grouped under a parent label named after the file.

GP Service Parameters:
    0 (Input):  files - Multivalue string of input PDF file paths
    1 (Output): output_pdf - File path of the merged PDF
"""

import arcpy
import os
import pikepdf


def get_order_structure(ocprops):
    """Extract the /Order array from OCProperties."""
    if not ocprops or "/D" not in ocprops:
        return []
    return ocprops["/D"].get("/Order", [])


def build_ocg_name_map(ocg_list):
    """Build a dict mapping OCG name -> OCG object."""
    result = {}
    for ocg in ocg_list:
        name = str(ocg.get("/Name", ""))
        result[name] = ocg
    return result


def rebuild_order(original_order, name_map):
    """Recreate an /Order structure using OCG objects from name_map.

    Walks the original nested order and swaps in the corresponding objects
    from name_map (which may be newly copied foreign objects).
    """
    result = pikepdf.Array()
    for item in original_order:
        if isinstance(item, pikepdf.Array):
            result.append(rebuild_order(item, name_map))
        elif hasattr(item, "get") and item.get("/Type") == pikepdf.Name.OCG:
            name = str(item.get("/Name", ""))
            if name in name_map:
                result.append(name_map[name])
        else:
            result.append(item)
    return result


def find_ocgs_by_objgen(pdf, exclude_objgens):
    """Find all OCG objects in pdf whose objgen is not in exclude_objgens."""
    ocgs = []
    for obj in pdf.objects:
        try:
            if (hasattr(obj, "get")
                    and obj.get("/Type") == pikepdf.Name.OCG
                    and obj.objgen not in exclude_objgens):
                ocgs.append(obj)
        except Exception:
            continue
    return ocgs


def merge_pdfs(input_paths, output_path):
    """Merge multiple layered PDFs into one, preserving OCG layer structure."""
    if len(input_paths) < 2:
        arcpy.AddError("Need at least 2 PDFs to merge.")
        return None

    base_pdf = pikepdf.open(input_paths[0])
    source_pdfs = []

    # Capture the base PDF's OCGs and order
    base_ocgs = list(base_pdf.Root.get("/OCProperties", {}).get("/OCGs", []))
    base_order = get_order_structure(base_pdf.Root.get("/OCProperties"))
    known_objgens = set(ocg.objgen for ocg in base_ocgs)

    all_ocgs = list(base_ocgs)
    merged_order = pikepdf.Array()

    # Add base PDF's group 
    base_label = os.path.splitext(os.path.basename(input_paths[0]))[0]
    base_name_map = build_ocg_name_map(base_ocgs)
    base_rebuilt = rebuild_order(base_order, base_name_map)
    merged_order.append(pikepdf.Array([pikepdf.String(base_label)] + list(base_rebuilt)))

    # Merge each additional PDF appending to the base pdf
    for path in input_paths[1:]:
        src = pikepdf.open(path)
        source_pdfs.append(src)

        src_order = get_order_structure(src.Root.get("/OCProperties"))

        # Extend pages — copies page objects and their OCGs into base_pdf
        base_pdf.pages.extend(src.pages)

        # Find the newly added OCGs
        new_ocgs = find_ocgs_by_objgen(base_pdf, known_objgens)

        # Track these so the next iteration excludes them
        for ocg in new_ocgs:
            known_objgens.add(ocg.objgen)

        all_ocgs.extend(new_ocgs)

        # Rebuild this PDF's order tree and add as a group
        label = os.path.splitext(os.path.basename(path))[0]
        name_map = build_ocg_name_map(new_ocgs)
        rebuilt = rebuild_order(src_order, name_map)
        merged_order.append(pikepdf.Array([pikepdf.String(label)] + list(rebuilt)))

        arcpy.AddMessage(f"  Added '{label}' with {len(new_ocgs)} layers")

    # final OCProperties
    all_registered = pikepdf.Array(all_ocgs)
    base_pdf.Root["/OCProperties"] = pikepdf.Dictionary({
        "/OCGs": all_registered,
        "/D": pikepdf.Dictionary({
            "/Order": merged_order,
            "/ON": pikepdf.Array(list(all_registered)),
            "/ListMode": pikepdf.Name.AllPages,
        }),
    })

    base_pdf.save(output_path)
    base_pdf.close()
    for src in source_pdfs:
        src.close()

    arcpy.AddMessage(f"Merged {len(input_paths)} PDFs ({len(all_ocgs)} total layers) ")
    arcpy.AddMessage(f"into: {output_path}")

    return output_path


if __name__ == "__main__":
    
    input_pdf_files = arcpy.GetParameter(0)
    output_file_name = arcpy.GetParameterAsText(1)
    scratch = arcpy.env.scratchFolder

    output_file = os.path.join(scratch, output_file_name)

    arcpy.AddMessage(f"Merging {len(input_pdf_files)} PDFs:")
    for pdf_file in input_pdf_files:
        arcpy.AddMessage(os.path.basename(pdf_file))

    merged_pdf_location = merge_pdfs(input_pdf_files, output_file)

    arcpy.SetParameterAsText(2, merged_pdf_location)
