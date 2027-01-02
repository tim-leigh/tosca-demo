"""qTest TC-88 Create Product (Lead to Opportunity, Oracle Sales).

As the Sales Administrator, create a Goods sales product with default unit
ALB, save it, and find it on the Products page with its product number.

Notes from the demo pod:
- AMY.FENG is inactive ("inactive for an extended period"), so the test signs
  in as BURT.LEE.
- Create Product defaults the Product Number from a sequence; the test notes
  it there. The Products page's Find (and its Advanced Search) searches by
  Product Number only, not by name, so the test searches the noted number and
  checks that the row shows the product's name.
- Only a new product is created; no catalog or price book is changed (qTest
  needs none). No deletes: each run leaves its product.
"""

from __future__ import annotations

import time

from fusion_common import create_sales_product, find_sales_products, sign_in


def test_tc88_create_product(tb) -> None:
    """TC-88 Create Product

    A new Goods sales product with a default unit is found with a product number.
    """
    fusion = sign_in(tb, "Sales Administrator")
    stamp = time.strftime("%y%m%d%H%M%S")
    name = f"TBox Product {stamp}"

    with tb.group(f"Create the product {name}"):
        number = create_sales_product(tb, fusion, name, f"TBox test product {stamp}")
        print("Product number:", number)

    with tb.group(f"Find product {number}"):
        rows = find_sales_products(tb, fusion, number)
        print("Products:", rows)
        match = [r for r in rows if r["Product Number"] == number]
        assert len(match) == 1 and match[0]["Name"] == name, rows
