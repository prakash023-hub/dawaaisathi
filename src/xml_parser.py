import re
import xml.etree.ElementTree as ET

def get_tag_name(element):
    """Return the tag name without its XML namespace."""
    return element.tag.split('}', 1)[-1] if '}' in element.tag else element.tag

def extract_sections(xml_file):

    tree = ET.parse(xml_file)
    root = tree.getroot()

    sections = []
    for element in root.iter():
        if get_tag_name(element) == "section":
            title = ""
            for child in element:
                if get_tag_name(child) == "title":
                    title = "".join(child.itertext()).strip()
                    break

            if title:
                sections.append(title)

    return sections
def extract_section_content(xml_file, search_title):

    tree = ET.parse(xml_file)
    root = tree.getroot()

    for element in root.iter():

        if get_tag_name(element) != "section":
            continue

        title = ""

        for child in element:
            if get_tag_name(child) == "title":
                title = " ".join("".join(child.itertext()).split())
                break

        if search_title.lower() in title.lower():

            content = " ".join(" ".join(element.itertext()).split())

            return title, content

    return None, None

def extract_pk_categories(xml_file):

    tree = ET.parse(xml_file)
    root = tree.getroot()

    categories = {}

    target_categories = [
        "Absorption",
        "Distribution",
        "Metabolism",
        "Elimination"
    ]

    for element in root.iter():

        if get_tag_name(element) != "section":
            continue

        for child in element:

            if get_tag_name(child) == "title":

                title = " ".join("".join(child.itertext()).split())

                if title in target_categories:

                    content = " ".join(
                        " ".join(element.itertext()).split()
                    )

                    categories[title] = content

    return categories

def inspect_pk_structure(xml_file):

    tree = ET.parse(xml_file)
    root = tree.getroot()

    for element in root.iter():

        if get_tag_name(element) == "section":

            for child in element:

                if get_tag_name(child) == "title":

                    title = " ".join(
                        "".join(child.itertext()).split()
                    )

                    if "Pharmacokinetics" in title:

                        print("Found section:", title)

                        for sub_element in element.iter():

                            if get_tag_name(sub_element) in [
                                "title",
                                "paragraph"
                            ]:
                                text = " ".join(
                                    "".join(sub_element.itertext()).split()
                                )

                                if text:
                                    print(
                                        get_tag_name(sub_element),
                                        ":", text[:200]
                                    )

def inspect_pk_children(xml_file):

    tree = ET.parse(xml_file)
    root = tree.getroot()

    for element in root.iter():

        if get_tag_name(element) == "section":

            for child in element:

                if get_tag_name(child) == "title":

                    title = " ".join(
                        "".join(child.itertext()).split()
                    )

                    if title == "12.3 Pharmacokinetics":

                        print("PK SECTION FOUND\n")

                        for sub in element:

                            print(
                                "Tag:", get_tag_name(sub),
                                "| Text:",
                                " ".join("".join(sub.itertext()).split())[:150]
                            )

                        return

def inspect_pk_text(xml_file):

    tree = ET.parse(xml_file)
    root = tree.getroot()

    for element in root.iter():

        if get_tag_name(element) == "section":

            title = ""

            for child in element:

                if get_tag_name(child) == "title":
                    title = " ".join(
                        "".join(child.itertext()).split()
                    )
                    break

            if title == "12.3 Pharmacokinetics":

                for child in element:

                    if get_tag_name(child) == "text":

                        for sub_element in child.iter():

                            print(
                                "Tag:",
                                get_tag_name(sub_element),
                                "| Text:",
                                " ".join(
                                    "".join(sub_element.itertext()).split()
                                )[:200]
                            )

                return

def extract_pk_categories(xml_file):

    tree = ET.parse(xml_file)
    root = tree.getroot()

    categories = {
        "Absorption": [],
        "Distribution": [],
        "Metabolism": [],
        "Elimination": []
    }

    target_categories = list(categories.keys())

    for section in root.iter():

        if get_tag_name(section) != "section":
            continue

        title = ""

        for child in section:

            if get_tag_name(child) == "title":
                title = " ".join(
                    "".join(child.itertext()).split()
                )
                break

        if title != "12.3 Pharmacokinetics":
            continue

        current_category = None

        for paragraph in section.iter():

            if get_tag_name(paragraph) != "paragraph":
                continue

            text = " ".join(
                "".join(paragraph.itertext()).split()
            )

            if text in target_categories:
                current_category = text
                continue

            if current_category and text:
                categories[current_category].append(text)

        break

    return {
        category: " ".join(contents)
        for category, contents in categories.items()
    }
