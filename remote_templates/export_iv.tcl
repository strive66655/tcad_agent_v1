# Sentaurus Visual 批处理导出 Id-Vg
set data [load_file IdVg_n25_des.plt]
set plot [create_plot -1d]
create_curve -plot $plot -dataset $data \
    -axisX "gate OuterVoltage" \
    -axisY "drain TotalCurrent"
export_curves -plot $plot -filename IdVg_auto.csv -format csv -overwrite
