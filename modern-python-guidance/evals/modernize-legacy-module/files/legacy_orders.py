import os
import json
import subprocess
import datetime
from typing import List, Dict, Optional


def load_orders(folder, names=[]):
    orders = []
    for f in os.listdir(folder):
        if f.endswith(".json"):
            fh = open(os.path.join(folder, f))
            data = json.load(fh)
            fh.close()
            for o in data:
                orders.append(o)
                names.append(o["customer"])
    return orders


def stamp(order: Dict) -> Dict:
    order["processed_at"] = datetime.datetime.utcnow().isoformat()
    return order


def find_order(orders: List[Dict], order_id: int) -> Optional[Dict]:
    for o in orders:
        if o["id"] == order_id:
            return o
    return None


def archive(folder, name):
    try:
        subprocess.call("tar czf %s.tgz %s" % (name, folder), shell=True)
    except:
        pass
