# 画像ファイルを解析して、pin情報を抽出する

from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import json
import os

def create_geojson_file(image_dir: str, output_json_path: str, force_create: bool = False) -> None:
    """
    画像ディレクトリを解析して、作成されたjsonファイルをまとめ、geojsonファイルを作成する
    """
    # 画像ディレクトリ以下のpin情報を取得する
    pins_data = create_pins_data(image_dir, force_create=force_create)

    # GeoJSON形式で生成
    geojson_data = {
        "type": "FeatureCollection",
        "features": []
    }
    for pin_data in pins_data:
        # 緯度経度がNoneの場合は、スキップ
        if pin_data["longitude"] is None or pin_data["latitude"] is None:
            continue

        feature = {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [pin_data["longitude"], pin_data["latitude"]]
            },
            "properties": {
                "datetime": pin_data["datetime"],
                "filename": pin_data["filename"],
                "name": pin_data["filename"].split(".")[0],
                "description": f"撮影日時: {pin_data['datetime']}"
            }
        }
        geojson_data["features"].append(feature)
    
    # GeoJSONファイルを出力
    with open(output_json_path, "w") as f:
        json.dump(geojson_data, f, indent=2)




def create_pins_data(image_dir: str, force_create: bool = False) -> list[dict]:
    """
    画像ディレクトリを解析して、pin情報を抽出する
    """
    # 画像ディレクトリのパスにあるファイルを取得する
    image_files = os.listdir(image_dir)
    pins_data = []
    # 画像ディレクトリのパスにあるファイルを解析して、pin情報を抽出する
    for image_file in image_files:
        # jsonファイルを除く
        if image_file.endswith(".json"):
            continue
        pin_data = create_one_pin_data(os.path.join(image_dir, image_file), force_create=force_create)
        pins_data.append(pin_data)

    return pins_data



def create_one_pin_data(image_path: str, force_create: bool = False) -> dict:
    """
    画像ファイルを解析して、exif情報からpin情報を抽出し、jsonファイルを作成する
    """
    # 出力するjsonファイルのパス
    # 画像ファイルの拡張子を`.json`に変更したパスを作成する
    image_file_extension = image_path.split(".")[-1]
    json_file_path = image_path.replace(f".{image_file_extension}", ".json")
    # ファイル名
    filename = os.path.basename(image_path)

    # jsonファイルがすでに存在する場合は、それを読み込む
    if os.path.exists(json_file_path) and not force_create:
        with open(json_file_path, "r") as f:
            pin_data = json.load(f)
        return pin_data

    # 画像ファイルのexif情報を取得する
    exif_data = get_exif_data(image_path)
    #print(exif_data)

    # 画像ファイルのexif情報から、緯度経度と、撮影日時を取得する
    # 緯度・経度を変換
    gps_info = exif_data.get("GPSInfo", {})
    latitude = None
    longitude = None
    if "GPSLatitude" in gps_info and "GPSLongitude" in gps_info:
        latitude = convert_to_degrees(gps_info["GPSLatitude"])
        if gps_info.get("GPSLatitudeRef") == "S":
            latitude = -latitude

        longitude = convert_to_degrees(gps_info["GPSLongitude"])
        if gps_info.get("GPSLongitudeRef") == "W":
            longitude = -longitude
    # 撮影日時を取得
    datetime0 = exif_data.get("DateTimeOriginal", None)
    # 2025:07:22 09:24:39形式から、2025/07/22 09:24:39形式（年月日の間だけ"/"）へ変換
    datetime = datetime0.replace(":", "/", 2)

    # オブジェクトを生成する
    pin_data = {
        "latitude": latitude,
        "longitude": longitude,
        "datetime": datetime,
        "filename": filename
    }
    
    # 緯度経度と、撮影日時をjsonファイルに出力する
    with open(json_file_path, "w") as f:
        json.dump(pin_data, f)
    
    return pin_data



def get_exif_data(image_path: str) -> dict:
    with Image.open(image_path) as img:
        exif_raw = img._getexif()
        if not exif_raw:
            return {}

        exif_data = {}
        for tag_id, value in exif_raw.items():
            tag_name = TAGS.get(tag_id, tag_id)
            if tag_name == "GPSInfo":
                gps_data = {}
                for gps_tag_id, gps_value in value.items():
                    gps_tag_name = GPSTAGS.get(gps_tag_id, gps_tag_id)
                    gps_data[gps_tag_name] = gps_value
                exif_data[tag_name] = gps_data
            else:
                exif_data[tag_name] = value

        return exif_data

    

def convert_to_degrees(value: tuple) -> float:
    """
    度分秒をfloatに変換する
    """
    d = float(value[0])  # IFDRational → float
    m = float(value[1])
    s = float(value[2])
    return d + (m / 60.0) + (s / 3600.0)



if __name__ == "__main__":
    image_dir = "public/images"
    output_json_path = "public/pins.geojson"
    create_geojson_file(image_dir, output_json_path, force_create=True)

    # test1
    #ret = create_one_pin_data("public/images/IMG_6199.JPG", force_create=True)
    #print(ret)

    # test2
    #ret = create_pins_data(image_dir, force_create=True)
    #print(ret)
