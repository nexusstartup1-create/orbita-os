"""installer_data.json per l'installatore di Asahi Linux: cosa mettere sul disco e quanto è grande."""
import json, os, sys
v, zip_, efi, b = sys.argv[1:]
g = lambda n: f"{os.path.getsize(os.path.join(b, n))}B"
print(json.dumps({"os_list": [{
    "name": f"Orbita OS {v}", "default_os_name": "Orbita OS", "boot_object": "m1n1.bin", "next_object": "m1n1/boot.bin",
    "package": zip_, "icon": "orbita.icns", "supported_fw": ["12.3", "12.3.1", "13.5"],
    "partitions": [
        {"name": "EFI", "type": "EFI", "size": g("esp.img"), "format": "fat", "volume_id": "0x" + efi.replace("-", "").lower(), "copy_firmware": True, "copy_installer_data": True, "source": "esp"},
        {"name": "Boot", "type": "Linux", "size": g("boot.img"), "image": "boot.img"},
        {"name": "Root", "type": "Linux", "size": g("root.img"), "expand": True, "image": "root.img"}]}]}, indent=2))
