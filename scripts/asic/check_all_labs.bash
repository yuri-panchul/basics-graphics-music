#!/usr/bin/env bash
#
#   Checks the sources of every lab that has 07_synthesize_for_asic.bash,
#   or of the labs under the given directories, with the first steps of
#   LibreLane: the Verilator lint and the slang front end of Yosys, without
#   synthesis. Each lab is checked as by
#
#       ASIC_LINT_ONLY=1 ./07_synthesize_for_asic.bash
#
#   with the reports in its run/asic_reports and the messages of the check
#   in its run/check_sources.log. At the end, the script prints a table of
#   the results. JOBS sets how many labs are checked at once, 3 by default.
#   The first lab is checked alone, with its messages on the terminal,
#   so that 07 can ask to download LibreLane if it is not installed.
#
#   Usage: scripts/asic/check_all_labs.bash [directory ...]
#

set -Eeuo pipefail  # See the meaning in scripts/README.md

script=$(basename "$0")
package_dir=$(readlink -f "$(dirname "$0")/../..")

# :-3 gives 3 when JOBS is unset or empty
jobs=${JOBS:-3}

info ()
{
    printf "\n%s: %s\n" "$script" "$*" 1>&2
}

#-----------------------------------------------------------------------------

# The old reports go first, so that the table cannot show the result
# of an earlier run when 07 stops before LibreLane starts

check_lab ()
{
    # :? stops the script if the directory is empty, instead of removing from /
    rm -rf "${1:?}/run/asic_reports"
    mkdir -p "$1/run"

    (
        cd "$1"
        ASIC_LINT_ONLY=1 bash ./07_synthesize_for_asic.bash
    ) < /dev/null > "$1/run/check_sources.log" 2>&1 || true
}

#-----------------------------------------------------------------------------

# The first error of the lab: from Verilator, from slang or Yosys,
# or the reason LibreLane gave for stopping

first_error ()
{
    local reports=$1/run/asic_reports

    {
        awk '/^%Error/ && !/Exiting due to/' "$reports/lint_messages.txt"
        awk '/: error: /'                    "$reports/synthesis_messages.txt"
        awk '/ERROR:/'                       "$reports/synthesis_messages.txt"
        awk 'NF'                             "$reports/error.log"
    } 2> /dev/null | head -n 1
}

#-----------------------------------------------------------------------------

# The numbers of errors and warnings of a summary.txt line, such as
# "Lint:   0 errors, 8 warnings in the sources", as "0 E,   8 W"

counts ()
{
    awk -v name="$1" 'index($0, name) == 1 {
                          sub(/^[^:]*: */, ""); split($0, n, /[^0-9]+/)
                          printf "%d E, %3d W", n[1], n[2]; found = 1
                      }
                      END { if (!found) printf "%-10s", "-" }' "$2"
}

#-----------------------------------------------------------------------------

if [ $# = 0 ]
then
    set -- "$package_dir"
fi

labs=()

while IFS= read -r f
do
    labs+=("$(readlink -f "$(dirname "$f")")")
done < <(find "$@" -name run -prune -o -name librelane_designs -prune  \
              -o -name 07_synthesize_for_asic.bash -print | sort)

if [ ${#labs[@]} = 0 ]
then
    info "error: no lab with 07_synthesize_for_asic.bash in $*"
    exit 1
fi

info "Checking the sources of ${#labs[@]} labs, the first one alone"

# :? stops the script if the directory is empty, instead of removing from /
rm -rf "${labs[0]:?}/run/asic_reports"
mkdir -p "${labs[0]}/run"

(
    cd "${labs[0]}"
    ASIC_LINT_ONLY=1 bash ./07_synthesize_for_asic.bash
) 2>&1 | tee "${labs[0]}/run/check_sources.log" 1>&2 || true

if [ ${#labs[@]} -gt 1 ]
then
    info "Checking the other $(( ${#labs[@]} - 1 )) labs, $jobs at a time"

    # xargs starts a new bash for each lab, which gets check_lab this way
    export -f check_lab

    # :1 leaves out the first lab, already checked
    printf "%s\0" "${labs[@]:1}"  \
        | xargs -0 -n 1 -P "$jobs" bash -c 'check_lab "$1"' check_lab
fi

#-----------------------------------------------------------------------------

passed=0

printf "\n%-7s %-14s %-14s %s\n" Result Lint Slang Lab

for lab in "${labs[@]}"
do
    summary=$lab/run/asic_reports/summary.txt

    # #$package_dir/ removes the directory of the repository from the start
    name=${lab#$package_dir/}

    if ! [ -f "$summary" ]
    then
        printf "%-7s %-14s %-14s %s\n" "no run" - - "$name"
        printf "%7s see %s\n" "" "$lab/run/check_sources.log"
        continue
    fi

    if grep -q "^The flow stopped" "$summary"
    then
        result=fails
    else
        result=passes
        passed=$((passed + 1))
    fi

    printf "%-7s %-14s %-14s %s\n" $result                \
        "$(counts "Lint:" "$summary")"                     \
        "$(counts "Slang front end:" "$summary")" "$name"

    if [ $result = fails ]
    then
        printf "%7s %s\n" "" "$(first_error "$lab" | cut -c 1-150)"
    fi
done

printf "\n%d of %d labs pass the Verilator lint and the slang front end\n"  \
    $passed ${#labs[@]}

[ $passed = ${#labs[@]} ]
