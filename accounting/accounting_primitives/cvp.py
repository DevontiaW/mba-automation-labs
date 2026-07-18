"""Cost-volume-profit analysis (Mowen 8e, Ch. 7).

Single-product CVP through a CostStructure (price, unit variable cost,
fixed cost): contribution margins, break-even in units and sales dollars,
target-income volumes, margin of safety, and operating leverage.
Multiple-product CVP through ProductLine sales mixes: package contribution
margin, break-even packages, and break-even sales dollars.

All functions work in exact arithmetic (floats, no rounding). Rounding to
whole units is a reporting decision, not a math one; callers that need
sellable units should apply math.ceil to break-even results.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class CostStructure:
    """A single product's CVP profile."""

    price: float
    unit_variable_cost: float
    fixed_cost: float

    def __post_init__(self):
        if self.price <= 0:
            raise ValueError("price must be positive")
        if self.unit_variable_cost < 0:
            raise ValueError("unit variable cost cannot be negative")
        if self.fixed_cost < 0:
            raise ValueError("fixed cost cannot be negative")

    # --- margins -----------------------------------------------------------

    @property
    def contribution_margin(self) -> float:
        """Contribution margin per unit: price − unit variable cost."""
        return self.price - self.unit_variable_cost

    @property
    def contribution_margin_ratio(self) -> float:
        """Contribution margin per sales dollar."""
        return self.contribution_margin / self.price

    @property
    def variable_cost_ratio(self) -> float:
        """Variable cost per sales dollar (= 1 − contribution margin ratio)."""
        return self.unit_variable_cost / self.price

    # --- income ------------------------------------------------------------

    def operating_income(self, units: float) -> float:
        return self.contribution_margin * units - self.fixed_cost

    def contribution_income_statement(self, units: float) -> dict:
        """Income statement organized by cost BEHAVIOR (variable vs fixed)."""
        sales = self.price * units
        variable = self.unit_variable_cost * units
        contribution = sales - variable
        return {
            "sales": sales,
            "variable_costs": variable,
            "contribution_margin": contribution,
            "fixed_costs": self.fixed_cost,
            "operating_income": contribution - self.fixed_cost,
        }

    # --- break-even and target income ---------------------------------------

    def _require_positive_margin(self):
        if self.contribution_margin <= 0:
            raise ValueError(
                "contribution margin must be positive, at "
                f"{self.contribution_margin:.2f} per unit, every sale widens "
                "the loss and no volume breaks even"
            )

    def break_even_units(self) -> float:
        """Units where operating income = 0: fixed cost / unit CM."""
        self._require_positive_margin()
        return self.fixed_cost / self.contribution_margin

    def break_even_sales(self) -> float:
        """Sales dollars where operating income = 0: fixed cost / CM ratio."""
        self._require_positive_margin()
        return self.fixed_cost / self.contribution_margin_ratio

    def units_for_target_income(self, target_income: float) -> float:
        """(Fixed cost + target income) / unit CM: 'break-even plus'."""
        self._require_positive_margin()
        return (self.fixed_cost + target_income) / self.contribution_margin

    def sales_for_target_income(self, target_income: float) -> float:
        self._require_positive_margin()
        return (self.fixed_cost + target_income) / self.contribution_margin_ratio

    def profit_change_from_sales_change(self, sales_change: float) -> float:
        """Change in operating income for a change in sales dollars
        (volume-driven, within the relevant range): CM ratio × Δsales."""
        return self.contribution_margin_ratio * sales_change

    # --- risk ----------------------------------------------------------------

    def margin_of_safety_units(self, units: float) -> float:
        return units - self.break_even_units()

    def margin_of_safety_sales(self, units: float) -> float:
        return self.price * units - self.break_even_sales()

    def margin_of_safety_ratio(self, units: float) -> float:
        """Margin of safety as a share of current sales."""
        return self.margin_of_safety_sales(units) / (self.price * units)

    def degree_of_operating_leverage(self, units: float) -> float:
        """Total CM / operating income. Multiplies %Δsales into %Δincome."""
        income = self.operating_income(units)
        if income <= 0:
            raise ValueError(
                "operating leverage is undefined at or below break-even "
                f"(operating income = {income:.2f})"
            )
        return (self.contribution_margin * units) / income


# --- multiple products -------------------------------------------------------


@dataclass(frozen=True)
class ProductLine:
    """One product inside a sales mix. mix_units is the product's share of
    the standard package (e.g. 3 bags for every 1 bottle -> 3 and 1)."""

    name: str
    price: float
    unit_variable_cost: float
    mix_units: float

    def __post_init__(self):
        if self.price <= 0:
            raise ValueError(f"{self.name}: price must be positive")
        if self.unit_variable_cost < 0:
            raise ValueError(f"{self.name}: unit variable cost cannot be negative")
        if self.mix_units <= 0:
            raise ValueError(f"{self.name}: mix units must be positive")

    @property
    def contribution_margin(self) -> float:
        return self.price - self.unit_variable_cost


def package_revenue(products: list[ProductLine]) -> float:
    return sum(p.price * p.mix_units for p in products)


def package_contribution_margin(products: list[ProductLine]) -> float:
    return sum(p.contribution_margin * p.mix_units for p in products)


def overall_cm_ratio(products: list[ProductLine]) -> float:
    """Weighted contribution margin per sales dollar across the mix."""
    return package_contribution_margin(products) / package_revenue(products)


def break_even_packages(products: list[ProductLine], fixed_cost: float) -> float:
    pkg_cm = package_contribution_margin(products)
    if pkg_cm <= 0:
        raise ValueError(
            "package contribution margin must be positive: this mix loses "
            "money on every package and no volume breaks even"
        )
    return fixed_cost / pkg_cm


def break_even_by_product(products: list[ProductLine], fixed_cost: float) -> dict:
    """Break-even units per product, holding the sales mix constant."""
    packages = break_even_packages(products, fixed_cost)
    return {p.name: packages * p.mix_units for p in products}


def break_even_sales_multi(products: list[ProductLine], fixed_cost: float) -> float:
    """Break-even sales dollars for the whole mix: fixed / overall CM ratio."""
    return fixed_cost / overall_cm_ratio(products)
