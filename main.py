
from src.xml_parser import extract_pk_categories

pk_data = extract_pk_categories(
    "data/metformin_label.xml"
)

for category, content in pk_data.items():

    print("\n==========", category, "==========")
    print(content[:500])
