valid_prefixes = ["PB", "PF", "PW", "PC"]
 
def parse_scan(raw_scan):
    #Given raw scanned text, returns the serial number, or None if it isn't recognised
    raw_scan = raw_scan.strip().upper()
 
    if not raw_scan.startswith("1S"):
        return None
 
    start_index = -1
    for prefix in valid_prefixes:
        if prefix in raw_scan:
            start_index = raw_scan.find(prefix)
            break
 
    if start_index == -1:
        return None
 
    return raw_scan[start_index:start_index + 8]



