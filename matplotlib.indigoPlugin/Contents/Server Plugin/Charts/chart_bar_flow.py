# noqa pylint: disable=too-many-lines, line-too-long, invalid-name, unused-argument, redefined-builtin, broad-except, fixme

"""
Creates the flow bar charts

All steps required to generate bar charts that use flow (time-series) data.
"""

# Built-in Modules
import itertools
from typing import Dict, List
# Third-party Modules
import numpy as np
from matplotlib import pyplot as plt
# My modules
import chart_tools  # noqa

LOG: Dict[str, List[str]] = chart_tools.LOG
PAYLOAD: dict             = chart_tools.payload
P_DICT: dict              = PAYLOAD['p_dict']
K_DICT: dict              = PAYLOAD['k_dict']
PROPS: dict               = PAYLOAD['props']
CHART_NAME: str           = PROPS['name']
PLUG_DICT: dict           = PAYLOAD['prefs']
BAR_COLORS: List[str]     = []
DATES_TO_DICT: list       = []
BAR_NUMBERS: List[int]    = []  # The number of each plotted bar, in the same order as the headers

chart_tools.chart_startup(file_name=__file__, props=PROPS, plug_dict=PLUG_DICT, payload=PAYLOAD, logger=LOG)

try:

    def __init__() -> None:
        """Initialize the flow bar chart module (no-op placeholder)."""

    num_obs = P_DICT['numObs']

    ax = chart_tools.make_chart_figure(width=P_DICT['chart_width'], height=P_DICT['chart_height'], p_dict=P_DICT)
    chart_tools.format_axis_y(ax=ax, p_dict=P_DICT, k_dict=K_DICT, logger=LOG)
    chart_tools.format_axis_y1_scale(ax=ax, p_dict=P_DICT, logger=LOG)

    for thing in range(1, 5, 1):

        suppress_bar = P_DICT.get(f'suppressBar{thing}', False)

        # If the bar is suppressed, remind the user they suppressed it.
        if suppress_bar:
            LOG['Info'].append(
                f"[{CHART_NAME}] Bar {thing} is suppressed by user setting. You can re-enable it "
                f"in the device configuration menu."
            )

        # Plot the bars. If 'suppressBar{thing}' is True, we skip it.
        if P_DICT[f'bar{thing}Source'] not in ("", "None") and not suppress_bar:

            # If the bar color is the same as the background color, alert the user.
            if P_DICT[f'bar{thing}Color'] == P_DICT['backgroundColor'] and not suppress_bar:
                LOG['Warning'].append(
                    f"[{CHART_NAME}] Bar {thing} color is the same as the background color (so "
                    f"you may not be able to see it)."
                )

            # Add bar color to list for later use
            BAR_COLORS.append(P_DICT[f'bar{thing}Color'])

            # Get the data and grab the header.
            dc = f"{PLUG_DICT['dataPath']}{P_DICT[f'bar{thing}Source']}"

            data_column = chart_tools.get_data(data_source=dc, logger=LOG)

            if PLUG_DICT['verboseLogging']:
                LOG['Threaddebug'].append(f"Data for bar {thing}: {data_column}")

            # Pull the headers
            P_DICT['headers'].append(data_column[0][1])
            BAR_NUMBERS.append(thing)
            del data_column[0]

            # Pull the observations into distinct lists for charting.
            for element in data_column:
                P_DICT[f'x_obs{thing}'].append(element[0])
                P_DICT[f'y_obs{thing}'].append(float(element[1]))

            # ================================ Prune Data =================================
            # Prune the data if warranted
            DATES_TO_DICT = P_DICT[f'x_obs{thing}']

            # Get limit -- if blank or none then zero limit.
            try:
                limit = float(PROPS['limitDataRangeLength'])
            except ValueError:
                limit = 0

            y_obs   = P_DICT[f'y_obs{thing}']
            new_old = PROPS['limitDataRange']
            if limit > 0:
                dtp = chart_tools.prune_data(
                    x_data=DATES_TO_DICT,
                    y_data=y_obs,
                    limit=limit,
                    new_old=new_old,
                    logger=LOG
                )
                DATES_TO_DICT, y_obs = dtp

            # Convert the date strings for charting.
            DATES_TO_DICT = chart_tools.format_dates(list_of_dates=DATES_TO_DICT, logger=LOG)

            # If the user sets the width to 0, this will perform an introspection of the dates to plot and get the
            # minimum of the difference between the dates.
            try:
                if float(P_DICT['barWidth']) == 0.0:
                    width = np.min(np.diff(DATES_TO_DICT)) * 0.8
                else:
                    width = float(P_DICT['barWidth'])
            except ValueError:
                width = 0.8

            # Early versions of matplotlib will truncate leading and trailing bars where the value is zero. With this
            # setting, we replace the Y values of zero with a very small positive value (0 becomes 1e-06). We get a
            # slice of the original data for annotations.
            annotation_values = y_obs[:]
            if P_DICT.get('showZeroBars', False):
                y_obs[num_obs * -1:] = [1e-06 if _ == 0 else _ for _ in y_obs[num_obs * -1:]]

            # Plot the bar. Note: hatching is not supported in the PNG backend.
            ax.bar(
                DATES_TO_DICT[num_obs * -1:],
                y_obs[num_obs * -1:],
                align='center',
                width=width,
                color=P_DICT[f'bar{thing}Color'],
                edgecolor=P_DICT[f'bar{thing}Color'],
                **K_DICT['k_bar']
            )

            _ = [P_DICT['data_array'].append(node) for node in y_obs[num_obs * -1:]]

            # If annotations desired, plot those too.
            annotate = P_DICT[f'bar{thing}Annotate']
            precision = int(PROPS.get(f'bar{thing}AnnotationPrecision', "0"))
            if annotate:
                for xy in zip(DATES_TO_DICT, annotation_values):
                    ax.annotate(
                        f"{float(xy[1]):.{precision}f}",
                        xy=xy,
                        xytext=(0, 0),
                        zorder=10,
                        **K_DICT['k_annotation']
                    )

    chart_tools.format_axis_x_ticks(ax=ax, p_dict=P_DICT, k_dict=K_DICT, logger=LOG)
    chart_tools.format_axis_y1_min_max(p_dict=P_DICT, logger=LOG)
    chart_tools.format_axis_x_label(dev=PROPS, p_dict=P_DICT, k_dict=K_DICT, logger=LOG)
    chart_tools.format_axis_y1_label(p_dict=P_DICT, k_dict=K_DICT, logger=LOG)

    # Add a patch so that we can have transparent charts but a filled plot area.
    chart_tools.add_transparent_fill_patch(ax=ax, p_dict=P_DICT)

    # ============================= Legend Properties =============================
    # Legend should be plotted before any other lines are plotted (like averages or custom line segments).

    if P_DICT['showLegend']:

        # Amend the headers if there are any custom legend entries defined.
        final_headers = []
        headers = P_DICT['headers']
        # headers = [_ for _ in P_DICT['headers']]
        # headers = [_.decode('utf-8') for _ in P_DICT['headers']]
        for number, header in zip(BAR_NUMBERS, headers):
            if P_DICT[f'bar{number}Legend'] == "":
                final_headers.append(header)
            else:
                final_headers.append(P_DICT[f'bar{number}Legend'])

        # Set the legend
        # Reorder the headers so that they fill by row instead of by column
        num_col = int(P_DICT['legendColumns'])
        iter_headers   = itertools.chain(*[final_headers[i::num_col] for i in range(num_col)])
        final_headers = list(iter_headers)

        iter_colors  = itertools.chain(*[BAR_COLORS[i::num_col] for i in range(num_col)])
        final_colors = list(iter_colors)

        legend = ax.legend(
            final_headers,
            loc='upper center',
            bbox_to_anchor=(0.5, -0.15),
            ncol=int(P_DICT['legendColumns']),
            prop={'size': float(P_DICT['legendFontSize'])}
        )

        # Set legend font color
        _ = [text.set_color(P_DICT['fontColor']) for text in legend.get_texts()]

        # Set legend bar colors
        num_handles = len(legend.legend_handles)
        _ = [legend.legend_handles[_].set_color(final_colors[_]) for _ in range(0, num_handles)]

        frame = legend.get_frame()
        frame.set_alpha(0)

    # =============================== Min/Max Lines ===============================
    # Note that these need to be plotted after the legend is established, otherwise some
    # characteristics of the min/max lines will take over the legend props.
    for thing in range(1, 5, 1):
        if P_DICT[f'plotBar{thing}Min']:
            ax.axhline(
                y=min(y_obs[num_obs * -1:]),
                color=P_DICT[f'bar{thing}Color'],
                **K_DICT['k_min']
            )
        if P_DICT[f'plotBar{thing}Max']:
            ax.axhline(
                y=max(y_obs[num_obs * -1:]),
                color=P_DICT[f'bar{thing}Color'],
                **K_DICT['k_max']
            )
        if PLUG_DICT.get('forceOriginLines', True):
            ax.axhline(y=0, color=P_DICT['spineColor'])

    chart_tools.format_custom_line_segments(
        ax=ax,
        plug_dict=PLUG_DICT,
        p_dict=P_DICT,
        k_dict=K_DICT,
        logger=LOG,
        orient="horiz"
    )
    chart_tools.format_grids(p_dict=P_DICT, k_dict=K_DICT, logger=LOG, axis_label='Y1')
    chart_tools.format_title(p_dict=P_DICT, k_dict=K_DICT, loc=(0.5, 0.98))
    chart_tools.format_axis_y1_ticks(p_dict=P_DICT, k_dict=K_DICT, logger=LOG)

    chart_tools.save(logger=LOG)

except Exception:
    chart_tools.report_exception(chart_name=CHART_NAME, logger=LOG, file_name=__file__)

chart_tools.output_log(logger=LOG)
