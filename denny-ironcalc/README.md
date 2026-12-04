# IronCalc on Umbrel

A spreadsheet editor for formulas, templates and Excel files

Open IronCalc from your Umbrel dashboard and sign in with your Umbrel account. Choose **Blank workbook**, import an `.xlsx` file, or start with a template. The dashboard opens the local HTTPS address on port `2080` so you can copy and paste cells and sharing links.

**Save your work.** IronCalc automatically saves editable workbooks in this browser profile. Choose **File → Download (.xlsx)** to keep a separate copy or move your work to another device. Removing this site's browser data also removes its local workbooks.

When importing a workbook created by software that leaves formula results empty, edit a referenced cell to recalculate the sheet before exporting. IronCalc 0.9.1 can otherwise write a cached value of zero alongside the formula.

**Share a copy.** Choose **Share** and copy the link. A recipient with access to your Umbrel can open that snapshot and choose **Save a copy** to edit it. Later edits to the original stay in your browser. The app stores shared snapshots in `data/workbooks/ironcalc.sqlite`, which is included in Umbrel app-data backups. A new share creates a new snapshot, and deleting the local workbook leaves its shared links available.

[IronCalc on GitHub](https://github.com/ironcalc/IronCalc) · [IronCalc documentation](https://docs.ironcalc.com/)
