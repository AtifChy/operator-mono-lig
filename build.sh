#!/bin/bash
set -e

mkdir -p build

build_font() {
    lig="$1"
    flags="$2"
    otf=${lig/Lig-/-}

    for source in "./fonts/$otf.otf" ./fonts/*/"$otf.otf" "./original/$otf.otf"; do
        if [ -f "$source" ]; then break; fi
    done
    if [ ! -f "$source" ] || [ ! -d "./ligature/$lig/glyphs" ]; then return 0; fi

    echo Building "$1"
    source_ttx="./build/source-$otf.ttx"
    ttx -f -o "$source_ttx" "$source"
    FONT_SOURCE_OTF="$source" FONT_TTX_PATH="$source_ttx" node index.js "$otf" "$flags"

    ttx -f "./build/$1.ttx"
    if [[ $lig == *"SSm"* ]]; then
        fea="./features/defaultSSm.fea"
    else
        fea="./features/default.fea"
    fi
    fonttools feaLib -v -o "./build/$1.otf" "$fea" "./build/$1.otf"
}

flags=
if [ "$1" = "--italics-hack-off" ]
then
    flags=$1
    shift
fi
if [ -n "$1" ]
then
    # build specified font
    build_font "$1" "$flags"
else
    # build all available fonts
    for d in ./ligature/*/ ; do
        build_font "$(basename "$d")" "$flags"
    done
fi
