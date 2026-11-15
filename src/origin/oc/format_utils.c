// Format-tree helpers called from LabTalk by origin.session.Origin.
// Trees are exchanged as XML files in the same layout DataPlot::GetFormat produces.
// Hand-built trees lack NodeIDs; UpdateThemeIDs fills them, otherwise ApplyFormat silently does nothing.
#include <Origin.h>

static bool _get_layer(string strLayer, GraphLayer& gl)
{
	if (strLayer.IsEmpty())
		gl = Project.ActiveLayer();
	else
		gl.Attach(strLayer);
	return gl.IsValid();
}

int oc_save_plot_format(string strLayer, int nPlot, string strFile)
{
	GraphLayer gl;
	if (!_get_layer(strLayer, gl))
		return 1;
	DataPlot dp = gl.DataPlots(nPlot);
	if (!dp.IsValid())
		return 2;
	Tree tr;
	tr = dp.GetFormat(FPB_ALL, FOB_ALL, true, false);  // last arg true -> empty tree for grouped plots
	return tr.Save(strFile) ? 0 : 3;
}

int oc_apply_plot_format(string strLayer, int nPlot, string strFile)
{
	GraphLayer gl;
	if (!_get_layer(strLayer, gl))
		return 1;
	DataPlot dp = gl.DataPlots(nPlot);
	if (!dp.IsValid())
		return 2;
	Tree tr;
	if (!tr.Load(strFile))
		return 3;
	if (dp.UpdateThemeIDs(tr.Root) != 0)
		return 5;
	return dp.ApplyFormat(tr, true, true) ? 0 : 4;
}

int oc_save_object_format(string strLayer, string strObj, string strFile)
{
	GraphLayer gl;
	if (!_get_layer(strLayer, gl))
		return 1;
	GraphObject go = gl.GraphObjects(strObj);
	if (!go.IsValid())
		return 2;
	Tree tr;
	tr = go.GetFormat(FPB_ALL, FOB_ALL, true, true);
	return tr.Save(strFile) ? 0 : 3;
}

int oc_apply_object_format(string strLayer, string strObj, string strFile)
{
	GraphLayer gl;
	if (!_get_layer(strLayer, gl))
		return 1;
	GraphObject go = gl.GraphObjects(strObj);
	if (!go.IsValid())
		return 2;
	Tree tr;
	if (!tr.Load(strFile))
		return 3;
	if (go.UpdateThemeIDs(tr.Root) != 0)
		return 5;
	return go.ApplyFormat(tr, true, true) ? 0 : 4;
}

int oc_save_page_format(string strLayer, string strFile)
{
	GraphLayer gl;
	if (!_get_layer(strLayer, gl))
		return 1;
	GraphPage gp = gl.GetPage();
	Tree tr;
	tr = gp.GetFormat(FPB_ALL, FOB_ALL, true, true);
	return tr.Save(strFile) ? 0 : 3;
}

int oc_apply_page_format(string strLayer, string strFile)
{
	GraphLayer gl;
	if (!_get_layer(strLayer, gl))
		return 1;
	GraphPage gp = gl.GetPage();
	Tree tr;
	if (!tr.Load(strFile))
		return 3;
	if (gp.UpdateThemeIDs(tr.Root) != 0)
		return 5;
	return gp.ApplyFormat(tr, true, true) ? 0 : 4;
}

int oc_save_layer_format(string strLayer, string strFile)
{
	GraphLayer gl;
	if (!_get_layer(strLayer, gl))
		return 1;
	Tree tr;
	tr = gl.GetFormat(FPB_ALL, FOB_ALL, true, true);
	return tr.Save(strFile) ? 0 : 3;
}

int oc_apply_layer_format(string strLayer, string strFile)
{
	GraphLayer gl;
	if (!_get_layer(strLayer, gl))
		return 1;
	Tree tr;
	if (!tr.Load(strFile))
		return 3;
	if (gl.UpdateThemeIDs(tr.Root) != 0)
		return 5;
	return gl.ApplyFormat(tr, true, true) ? 0 : 4;
}
