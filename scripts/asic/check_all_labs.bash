#!/usr/bin/env bash
#
#   Checks the sources of every lab that has 07_synthesize_for_asic.bash,
#   or of the labs under the given directories, with the first steps of
#   LibreLane: the Verilator lint and the slang front end of Yosys, without
#   synthesis. Each lab is checked as by
#
#       ASIC_LINT_ONLY=1 ./07_synthesize_for_asic.bash
#
#   with the report in its run/asic_summary_report_for_front_end_rtl_designer.txt
#   and the messages of the check in its run/check_sources.log. At the end,
#   the script prints a table of the results. JOBS sets how many labs are checked at once, 3 by default.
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

report=run/asic_summary_report_for_front_end_rtl_designer.txt

# The old report goes first, so that the table cannot show the result
# of an earlier run when 07 stops before LibreLane starts

check_lab ()
{
    # :? stops the script if the directory is empty, instead of removing from /
    rm -f "${1:?}/$report"
    mkdir -p "$1/run"

    (
        cd "$1"
        ASIC_LINT_ONLY=1 bash ./07_synthesize_for_asic.bash
    ) < /dev/null > "$1/run/check_sources.log" 2>&1 || true
}

#-----------------------------------------------------------------------------

# The first error of the lab: the first message under the line of the
# report where the flow stops, or that line itself

first_error ()
{
    awk '/^Stops at / { stops = 1; text = $0; next }
         stops && /^    [^ ]/ { sub(/^ +/, ""); text = $0; exit }
         stops && /^[^ ]/ { exit }
         END { print text }' "$1/$report"
}

#-----------------------------------------------------------------------------

# The numbers of the errors and the warnings of a stage of the report, as
# "0 E,   8 W". The report gives the errors only where the flow stops, such
# as "Stops at Checker.LintErrors with an error: 2 lint errors", and the
# warnings in lines such as "8 warnings at lint". A stage after the one
# where the flow stops did not run, and it shows as "-".

counts ()
{
    awk -v stage="$1" -v steps="$2" -v later="$3" '
        $0 ~ "^Stops at (" steps ") with an error: [0-9]+ " {
            split($0, words, ": ")
            errors = words[2] + 0
        }

        $0 ~ "^Stops at (" steps ") with an error"  { stopped = 1 }
        $0 ~ "^Stops at (" later ") with an error"  { skipped = 1 }
        $0 ~ "^[0-9]+ warnings? at " stage "$"     { warnings = $1 }

        END {
            if (skipped)
                printf "%-10s", "-"
            else
                printf "%d E, %3d W", stopped && !errors ? 1 : errors, warnings
        }' "$4"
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
rm -f "${labs[0]:?}/$report"
mkdir -p "${labs[0]}/run"

(
    cd "${labs[0]}"
    ASIC_LINT_ONLY=1 bash ./07_synthesize_for_asic.bash
) 2>&1 | tee "${labs[0]}/run/check_sources.log" 1>&2 || true

if [ ${#labs[@]} -gt 1 ]
then
    info "Checking the other $(( ${#labs[@]} - 1 )) labs, $jobs at a time"

    # Each bash started by xargs needs both check_lab and the report path
    export report
    export -f check_lab

    # :1 leaves out the first lab, already checked
    printf "%s\0" "${labs[@]:1}"  \
        | xargs -0 -n 1 -P "$jobs" bash -ec 'check_lab "$1"' check_lab
fi

#-----------------------------------------------------------------------------

passed=0

printf "\n%-7s %-14s %-14s %s\n" Result Lint Slang Lab

for lab in "${labs[@]}"
do
    summary=$lab/$report

    # #$package_dir/ removes the directory of the repository from the start
    name=${lab#$package_dir/}

    if ! [ -f "$summary" ]
    then
        printf "%-7s %-14s %-14s %s\n" "no run" - - "$name"
        printf "%7s see %s\n" "" "$lab/run/check_sources.log"
        continue
    fi

    if grep -q "^Stops at " "$summary"
    then
        result=fails
    else
        result=passes
        passed=$((passed + 1))
    fi

    printf "%-7s %-14s %-14s %s\n" $result                                              \
        "$(counts lint "Verilator.Lint|Checker.Lint[A-Za-z]*" "^$" "$summary")"         \
        "$(counts synthesis "Yosys.JsonHeader" "Verilator.Lint|Checker.Lint[A-Za-z]*"  \
                  "$summary")" "$name"

    if [ $result = fails ]
    then
        printf "%7s %s\n" "" "$(first_error "$lab" | cut -c 1-150)"
    fi
done

printf "\n%d of %d labs pass the Verilator lint and the slang front end\n"  \
    $passed ${#labs[@]}

[ $passed = ${#labs[@]} ]
