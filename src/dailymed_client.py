import requests
BASE_URL = ("https://dailymed.nlm.nih.gov/dailymed/services/v2/spls.json")

def search_drug(drug_name):
    params = {"drug_name": drug_name,
              "name_type": "both",
              "pagesize": 10,
              "page": 1}
    response = requests.get(BASE_URL, params=params,timeout=30)
    return response.json()
def download_label_xml(setid, output_path):

    url = f"https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{setid}.xml"

    response = requests.get(url, timeout=30)

    response.raise_for_status()

    with open(output_path, "wb") as file:
        file.write(response.content)

    return len(response.content)