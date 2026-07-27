#!/usr/bin/awk -f
# Extrait les modules importés et liste les fichiers où ils apparaissent.
function trim(s){ gsub(/^[ \t]+|[ \t]+$/, "", s); return s }
function add(mod, file){
    if (mod == "") return
    # supprime les points initiaux (imports relatifs)
    sub(/^\.+/, "", mod)
    key = mod SUBSEP file
    if (!(key in seen)){
        seen[key] = 1
        if (files[mod] == "") files[mod] = file
        else files[mod] = files[mod] ";" file
        count[mod]++
    }
}
# from X import Y
/^[ \t]*from[ \t]+/ {
    line = $0
    sub(/^[ \t]*from[ \t]+/, "", line)
    split(line, a, /[ \t]+/)
    mod = trim(a[1])
    add(mod, FILENAME)
    next
}
# import a, b as c
/^[ \t]*import[ \t]+/ {
    line = $0
    sub(/^[ \t]*import[ \t]+/, "", line)
    n = split(line, arr, ",")
    for (i = 1; i <= n; i++){
        s = arr[i]
        sub(/[ \t]*as[ \t].*/, "", s)
        mod = trim(s)
        add(mod, FILENAME)
    }
    next
}
END {
    for (mod in count){
        if (count[mod] > 1){
            printf "%s : %d fichiers\n", mod, count[mod]
            n = split(files[mod], fl, ";")
            for (i = 1; i <= n; i++) printf "  - %s\n", fl[i]
            print ""
        }
    }
}