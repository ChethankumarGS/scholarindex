"""Articles per journal and year, computed with pandas from the store."""
import pandas as pd


def summarize(rows: list) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=["doi", "journal", "year"])
    if df.empty:
        return df
    return df.groupby(["journal", "year"]).size().reset_index(name="articles").sort_values(["journal", "year"])
