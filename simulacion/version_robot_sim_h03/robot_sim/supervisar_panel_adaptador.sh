# Funciones para procesos hijos del mismo shell.
vigilar_panel_adaptador() {
  local panelpid=$1 adaptadorpid=$2
  wait -n "$panelpid" "$adaptadorpid" || true
  if ! kill -0 "$adaptadorpid" 2>/dev/null; then
    echo "ERROR: adaptador /joint_states termino; cerrando el banco" >&2
    return 1
  fi
  return 0
}
