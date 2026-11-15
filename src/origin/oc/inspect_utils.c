// Project inspection helpers called from LabTalk by origin.inspect.
// oc_dump_graph(page, dir) writes into dir:
//   page.xml, L<i>.xml, L<i>_P<j>.xml, L<i>_O_<name>.xml  (full format trees)
//   index.txt  (one line per layer / plot / object: kind, ids, name, data range)
#include <Origin.h>

int oc_dump_graph(string strPage, string strDir)
{
	GraphPage gp(strPage);
	if (!gp.IsValid())
		return 1;
	Tree tr;
	tr = gp.GetFormat(FPB_ALL, FOB_ALL, true, true);
	tr.Save(strDir + "\\page.xml");

	string strIndex;
	int nL = 0;
	foreach(GraphLayer gl in gp.Layers)
	{
		nL++;
		strIndex += "layer\t" + nL + "\t" + gl.GetName() + "\n";
		Tree trl;
		trl = gl.GetFormat(FPB_ALL, FOB_ALL, true, true);
		trl.Save(strDir + "\\L" + nL + ".xml");

		int nP = 0;
		foreach(DataPlot dp in gl.DataPlots)
		{
			nP++;
			string strRange;
			DataRange dr;
			if (dp.GetDataRange(dr))
				strRange = dr.GetDescription();
			strIndex += "plot\t" + nL + "\t" + nP + "\t" + dp.GetDatasetName() + "\t" + strRange + "\n";
			Tree trd;
			trd = dp.GetFormat(FPB_ALL, FOB_ALL, true, false);  // bGetTheme=true returns an empty tree for grouped plots
			trd.Save(strDir + "\\L" + nL + "_P" + nP + ".xml");
		}

		foreach(GraphObject go in gl.GraphObjects)
		{
			string strName = go.GetName();
			strIndex += "object\t" + nL + "\t" + strName + "\n";
			Tree tro;
			tro = go.GetFormat(FPB_ALL, FOB_ALL, true, true);
			tro.Save(strDir + "\\L" + nL + "_O_" + strName + ".xml");
		}
	}
	file f;
	if (!f.Open(strDir + "\\index.txt", file::modeCreate | file::modeWrite))
		return 3;
	f.Write(strIndex.GetBuffer(strIndex.GetLength()), strIndex.GetLength());
	strIndex.ReleaseBuffer();
	f.Close();
	return 0;
}
