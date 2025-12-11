import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

ADOBE_FONT_PATH = (
    Path(os.environ.get("APPDATA", "")) / "Adobe" / "CoreSync" / "plugins" / "livetype"
)
ADOBE_FONT_XML_PATH = ADOBE_FONT_PATH / "c" / "entitlements.xml"
DEST_DIR = Path("./adobe_fonts")


@dataclass(frozen=True)
class FontInfo:
    font_id: str
    family_name: str

    @property
    def source_path(self) -> Path:
        return ADOBE_FONT_PATH / "r" / self.font_id

    @property
    def destination_path(self) -> Path:
        return DEST_DIR / self.family_name


def parse_entitlements_xml(xml_path: Path) -> ET.Element | None:
    if not xml_path.exists():
        print("entitlements.xml が見つかりません。")
        return None

    try:
        tree = ET.parse(xml_path)  # noqa: S314
        return tree.getroot()
    except ET.ParseError as e:
        print(f"XMLのパースに失敗しました: {e}")
        return None


def extract_font_info(font_element: ET.Element) -> FontInfo | None:
    font_id = (font_element.findtext("id") or "").strip()
    if not font_id.isdigit():
        return None

    properties = font_element.find("properties")
    if properties is None:
        return None

    family_name = (properties.findtext("familyName") or "").strip()
    if not family_name:
        return None

    return FontInfo(font_id=font_id, family_name=family_name)


def create_symlink(font_info: FontInfo) -> bool:
    if font_info.destination_path.exists():
        print(f"既に存在: {font_info.destination_path}")
        return False

    try:
        os.symlink(font_info.source_path, font_info.destination_path)
        return True
    except OSError as e:
        print(f"シンボリックリンクの作成に失敗しました: {font_info.family_name} - {e}")
        return False


def process_fonts(root: ET.Element) -> int:
    fonts_node = root.find("fonts")
    if fonts_node is None:
        print("fonts ノードが見つかりません。")
        return 0

    fonts = fonts_node.findall("font")

    created_count = 0
    for font in fonts:
        font_info = extract_font_info(font)
        if font_info is None:
            continue

        if create_symlink(font_info):
            created_count += 1

    return created_count


def main() -> None:
    root = parse_entitlements_xml(ADOBE_FONT_XML_PATH)
    if root is None:
        return

    DEST_DIR.mkdir(parents=True, exist_ok=True)
    created_count = process_fonts(root)
    print(f"完了: {created_count}個のシンボリックリンクを作成しました。")


if __name__ == "__main__":
    main()
