"""Build an unsigned Windows 11 x64 MSIX for Partner Center, never install or sign."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
import zipfile

from scripts.windows_build import APP, ROOT, TITLE, freeze, include_notices

# Store package versions require a nonzero major and reserve the last part for Store.
PACKAGE_VERSION = "1.0.1.0"
STORE_FIELDS = ("MOMO_STORE_IDENTITY", "MOMO_STORE_PUBLISHER", "MOMO_STORE_PUBLISHER_DISPLAY_NAME")
DESCRIPTION = "한국 출생자의 원국과 대운을 계산하고 저장한 명식에서 세운과 절운을 비교합니다."
FOUNDATION = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
UAP = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
LOGOS = {"StoreLogo": 50, "Square44x44Logo": 44, "Square150x150Logo": 150}


def identity(test: bool) -> tuple[str, str, str]:
    """Read only from this process and keep the values out of tool environments."""
    if test:
        name, publisher, display = "Example.MomoManseCalendar.Test", "CN=Example", "Example"
    else:
        name, publisher, display = (os.environ.get(key, "") for key in STORE_FIELDS)
    for key in STORE_FIELDS:
        if key in os.environ:
            del os.environ[key]
    if not (re.fullmatch(r"[A-Za-z0-9.-]{3,50}", name)
            and publisher.startswith("CN=") and publisher[3:].strip() and display.strip()
            and publisher.isprintable() and display.isprintable()):
        raise SystemExit("Check the three Store environment variables: " + ", ".join(STORE_FIELDS))
    return name, publisher, display


def write_manifest(app: Path, fields: tuple[str, str, str]):
    name, publisher, display = fields
    package = ET.Element("Package", {
        "xmlns": FOUNDATION, "xmlns:uap": UAP, "xmlns:uap10": UAP + "/10",
        "xmlns:rescap": FOUNDATION + "/restrictedcapabilities",
        "IgnorableNamespaces": "uap uap10 rescap",
    })
    ET.SubElement(package, "Identity", Name=name, Publisher=publisher,
                  ProcessorArchitecture="x64", Version=PACKAGE_VERSION)
    properties = ET.SubElement(package, "Properties")
    ET.SubElement(properties, "DisplayName").text = TITLE
    ET.SubElement(properties, "PublisherDisplayName").text = display
    ET.SubElement(properties, "Description").text = DESCRIPTION
    ET.SubElement(properties, "Logo").text = r"Assets\StoreLogo.png"
    ET.SubElement(ET.SubElement(package, "Resources"), "Resource", Language="ko-KR")
    ET.SubElement(ET.SubElement(package, "Dependencies"), "TargetDeviceFamily",
                  Name="Windows.Desktop", MinVersion="10.0.22000.0", MaxVersionTested="10.0.26100.0")
    ET.SubElement(ET.SubElement(package, "Capabilities"), "rescap:Capability", Name="runFullTrust")
    application = ET.SubElement(ET.SubElement(package, "Applications"), "Application", {
        "Id": APP, "Executable": f"{APP}.exe",
        "uap10:RuntimeBehavior": "packagedClassicApp", "uap10:TrustLevel": "mediumIL",
    })
    ET.SubElement(application, "uap:VisualElements", DisplayName=TITLE, Description=DESCRIPTION,
                  Square44x44Logo=r"Assets\Square44x44Logo.png",
                  Square150x150Logo=r"Assets\Square150x150Logo.png", BackgroundColor="transparent")
    ET.indent(package)
    ET.ElementTree(package).write(app / "AppxManifest.xml", encoding="utf-8", xml_declaration=True)


def write_logos(app: Path):
    from PIL import Image, ImageOps

    folder = app / "Assets"
    folder.mkdir()
    with Image.open(ROOT / "mansecalendar" / "momo.png", formats=("PNG",)) as image:
        original = image.convert("RGBA")
        for name, size in LOGOS.items():
            logo = ImageOps.pad(original, (size, size), method=Image.Resampling.LANCZOS,
                                color=(0, 0, 0, 0))
            logo.save(folder / f"{name}.png")


def check_package(package: Path, fields: tuple[str, str, str]):
    name, publisher, display = fields
    with zipfile.ZipFile(package) as archive:
        required = {
            "AppxBlockMap.xml", "AppxManifest.xml", "[Content_Types].xml", f"{APP}.exe",
            "LICENSE", "NOTICE.md", "WINDOWS_NOTICES.md", "PRIVACY.md", "licenses/Python-LICENSE.txt",
            "_internal/mansecalendar/momo.png", "_internal/mansecalendar/places.csv.gz",
            "_internal/tzdata/zoneinfo/Asia/Seoul", *(f"Assets/{key}.png" for key in LOGOS),
        }
        files = {filename.replace("\\", "/") for filename in archive.namelist()}
        if not required <= files or "AppxSignature.p7x" in files or archive.testzip() is not None:
            raise SystemExit("MSIX payload verification failed.")
        parsed = ET.fromstring(archive.read("AppxManifest.xml"))
        node = parsed.find(f"{{{FOUNDATION}}}Identity")
        if (node is None or node.get("Name") != name or node.get("Publisher") != publisher
                or node.get("Version") != PACKAGE_VERSION or node.get("ProcessorArchitecture") != "x64"
                or parsed.findtext("{*}Properties/{*}PublisherDisplayName") != display):
            raise SystemExit("MSIX identity verification failed.")


def build(makeappx: Path, test: bool) -> Path:
    tool = makeappx.resolve()
    if tool.name.lower() != "makeappx.exe" or not tool.is_file():
        raise SystemExit("Specify the Windows SDK MakeAppx.exe using --makeappx.")
    fields = identity(test)
    with TemporaryDirectory(prefix="momo-store-") as directory:
        work = Path(directory)
        app, _ = freeze(work)
        include_notices(app)
        shutil.copyfile(ROOT / "docs" / "PRIVACY.md", app / "PRIVACY.md")
        write_logos(app)
        write_manifest(app, fields)
        prefix = "TEST-ONLY-" if test else ""
        package = work / f"{prefix}{APP}-Store-{PACKAGE_VERSION}-x64.msix"
        # SDK diagnostics can echo the private manifest, even on failure.
        result = subprocess.run(
            [tool, "pack", "/d", app, "/p", package, "/h", "SHA256"],
            cwd=work, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        if result.returncode:
            raise SystemExit(f"MakeAppx failed (0x{result.returncode & 0xffffffff:08X}).")
        check_package(package, fields)
        destination = ROOT / "dist" / package.name
        destination.parent.mkdir(exist_ok=True)
        shutil.copyfile(package, destination)
        return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--makeappx", type=Path, required=True, help="Windows SDK MakeAppx.exe")
    parser.add_argument("--test", action="store_true", help="Use a synthetic identity. Never submit this output.")
    args = parser.parse_args()
    try:
        output = build(args.makeappx, args.test)
        with output.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
    except Exception:
        raise SystemExit("Store build failed. Check the SDK, build environment and package inputs.") from None
    print(f"SHA256 ({output.name}) = {digest}")


if __name__ == "__main__":
    main()
