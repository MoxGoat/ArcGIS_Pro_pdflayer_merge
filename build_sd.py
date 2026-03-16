"""Build script to create a .sd (Service Definition) file from the .atbx toolbox.

Requires a self-hosted agent with ArcGIS Pro and a licensed arcpy environment.

Usage:
    python build_sd.py [--server-url https://your-server/arcgis]
                       [--service-name MergePDFLayers]
                       [--folder PDFServices]
                       [--output output/MergePDFLayers.sd]
"""

import argparse
import arcpy
import os
import sys


def build_sd(toolbox_path, server_url, service_name, folder, output_path):
    """Create a .sd file from the toolbox's script tool."""
    if not os.path.exists(toolbox_path):
        print(f"ERROR: Toolbox not found: {toolbox_path}")
        sys.exit(1)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    sddraft_path = output_path.replace(".sd", ".sddraft")

    # Import the toolbox and get a reference to the tool result
    arcpy.ImportToolbox(toolbox_path)
    tool_name = "MergePDFLayers"

    print(f"Creating .sddraft for '{tool_name}' from: {toolbox_path}")

    # Create the .sddraft from the tool
    arcpy.CreateGPSDDraft(
        result=None,
        out_sddraft=sddraft_path,
        service_name=service_name,
        server_type="ARCGIS_SERVER",
        connection_file_path=server_url,
        copy_data_to_server=True,
        folder_name=folder,
        summary=f"{service_name} - Merge layered PDF maps preserving OCG layers",
        tags="pdf,merge,layers,ocg",
        executionType="Asynchronous",
    )

    print(f"Created .sddraft: {sddraft_path}")

    # Stage the service definition
    arcpy.server.StageService(sddraft_path, output_path)
    print(f"Created .sd: {output_path}")

    # Clean up the .sddraft
    if os.path.exists(sddraft_path):
        os.remove(sddraft_path)

    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build .sd file from .atbx toolbox")
    parser.add_argument(
        "--toolbox",
        default=os.path.join(os.path.dirname(__file__), "MergePDFLayers.atbx"),
        help="Path to the .atbx toolbox (default: MergePDFLayers.atbx)",
    )
    parser.add_argument(
        "--server-url",
        default="https://localhost/arcgis",
        help="ArcGIS Server connection URL",
    )
    parser.add_argument(
        "--service-name",
        default="MergePDFLayers",
        help="GP service name (default: MergePDFLayers)",
    )
    parser.add_argument(
        "--folder",
        default="PDFServices",
        help="Server folder name (default: PDFServices)",
    )
    parser.add_argument(
        "--output",
        default=os.path.join(os.path.dirname(__file__), "output", "MergePDFLayers.sd"),
        help="Output .sd file path",
    )

    args = parser.parse_args()
    build_sd(args.toolbox, args.server_url, args.service_name, args.folder, args.output)
