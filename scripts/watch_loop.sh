#!/bin/bash
# Fast-loop runner for watch.yml. Runs INSIDE the emulator step. Only runs this repo's own scripts
# on commits pushed to the `wip` branch. Not a remote shell: no input other than the commit itself.
# env: GH_REPO, REF_TOKEN (private results repo), ANDROID_HOME, APKTOOL_JAR, PRISTINE (decompiled base dir)
set -u
exec > >(tee /tmp/loop.log) 2>&1
set -o pipefail
hb(){ # heartbeat: push loop.log tail to results branch so progress is visible without job logs
  local R=/tmp/hbrepo; rm -rf $R
  git clone -q "https://x-access-token:${REF_TOKEN:-none}@github.com/vjumbo264/saltyflaw-reference.git" $R >/dev/null 2>&1 || { echo "hb: clone failed (REF_TOKEN set? ${REF_TOKEN:+yes})"; return; }
  ( cd $R; git config user.name watch; git config user.email watch@example.invalid
    git checkout -q wip-results 2>/dev/null || git checkout -q --orphan wip-results
    mkdir -p watch; { echo "$(date -u +%FT%TZ) $1"; tail -80 /tmp/loop.log; } > watch/heartbeat.txt
    git add -A; git commit -qm "hb" ; git push -q -f origin wip-results >/dev/null 2>&1 ) 
}
hb "loop script started, sdk=$ANDROID_HOME pristine=$(ls $PRISTINE 2>&1 | head -3 | tr '\n' ' ')"
REPO_DIR=${REPO_DIR:-$PWD}; BRANCH=${WATCH_BRANCH:-wip-dev}; PKG=com.motionsalt.saltyflaw
LAST=""; IDLE_LIMIT=1800; LAST_ACTIVITY=$(date +%s)
BT="$ANDROID_HOME/build-tools/35.0.0"
KS=/tmp/watch.jks
[ -f $KS ] || keytool -genkeypair -keystore $KS -storepass watchpass -keypass watchpass -alias w -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=watch" >/dev/null 2>&1
git -C "$REPO_DIR" config user.name watch; git -C "$REPO_DIR" config user.email watch@example.invalid
publish(){ # $1 = outdir, $2 = sha
  local R=/tmp/results; rm -rf $R
  git clone -q "https://x-access-token:${REF_TOKEN}@github.com/vjumbo264/saltyflaw-reference.git" $R 2>/dev/null || return
  cd $R; git config user.name watch; git config user.email watch@example.invalid; git checkout -q wip-results 2>/dev/null || git checkout -q --orphan wip-results
  mkdir -p watch/latest; rm -rf watch/latest/*; cp -r "$1"/. watch/latest/; mkdir -p watch/history/$2; cp "$1"/report.md watch/history/$2/ 2>/dev/null
  git add -A; git commit -qm "watch $2" || echo "publish: commit failed"; git push -q -f origin wip-results || echo "publish: push failed"; cd "$REPO_DIR"
}
while true; do
  now=$(date +%s)
  if [ $((now-LAST_ACTIVITY)) -gt $IDLE_LIMIT ]; then echo "idle 30 min, exiting"; break; fi
  git -C "$REPO_DIR" fetch -q origin $BRANCH 2>/dev/null || { sleep 25; continue; }
  SHA=$(git -C "$REPO_DIR" rev-parse origin/$BRANCH 2>/dev/null)
  if [ -z "$SHA" ] || [ "$SHA" = "$LAST" ]; then sleep 25; continue; fi
  LAST=$SHA; LAST_ACTIVITY=$(date +%s); T0=$(date +%s); echo "new commit $SHA"; hb "new commit $SHA, building"
  git -C "$REPO_DIR" checkout -q -f $SHA
  OUT=/tmp/watch-out; rm -rf $OUT; mkdir -p $OUT; : > $OUT/report.md
  echo "# watch $SHA" >> $OUT/report.md
  rm -rf /tmp/work-app; cp -r "$PRISTINE" /tmp/work-app
  FLOW=$(cat "$REPO_DIR/tests/watch/current-flow.txt" 2>/dev/null || echo smoke)
  if python3 scripts/apply_patches.py --work-dir /tmp/work-app --repo-root "$REPO_DIR" --version-name 1.6.0-watch --version-code 99999 --version-label watch --report-md $OUT/rebase.md --report-json $OUT/rebase.json > $OUT/apply.log 2>&1 \
   && python3 scripts/build_apk.py --work-dir /tmp/work-app --repo-root "$REPO_DIR" --out-dir /tmp/watch-apks --apktool-jar "$APKTOOL_JAR" --android-jar "$ANDROID_HOME/platforms/android-35/android.jar" --d8-bin $BT/d8 --zipalign-bin $BT/zipalign --apksigner-bin $BT/apksigner --version-name 1.6.0-watch --keystore $KS --store-pass watchpass --key-alias w --key-pass watchpass > $OUT/build.log 2>&1; then
    T1=$(date +%s); hb "build ok, running flow $FLOW"; echo "- build ok in $((T1-T0))s" >> $OUT/report.md
    APK=$(ls /tmp/watch-apks/*universal*.apk | head -1)
    adb shell pm clear $PKG >/dev/null 2>&1
    adb logcat -c; (adb logcat -s SaltyFlaw:I AndroidRuntime:E > $OUT/sf_stream.txt 2>&1 </dev/null &) ; LCPID=$!
    adb shell screenrecord --time-limit 120 /sdcard/rec.mp4 >/dev/null 2>&1 </dev/null &
    timeout 900 bash "$REPO_DIR/tests/flows/$FLOW/run.sh" "$APK" $OUT/flow > $OUT/flow.log 2>&1 </dev/null; echo "flow exit $?" >> $OUT/report.md; hb "flow finished"
    adb shell pkill -2 screenrecord >/dev/null 2>&1; sleep 2; adb pull /sdcard/rec.mp4 $OUT/recording.mp4 >/dev/null 2>&1
    sleep 2; pkill -f "logcat -s SaltyFlaw" ; mv $OUT/sf_stream.txt $OUT/sf_log.txt; adb logcat -d | grep -c "FATAL EXCEPTION" > $OUT/fatal_count.txt
    T2=$(date +%s)
    echo "- flow '$FLOW' done; commit-to-screenshot $((T2-T0))s" >> $OUT/report.md
    cat $OUT/fatal_count.txt | sed 's/^/- fatal exceptions: /' >> $OUT/report.md
    [ -f $OUT/flow/steps.txt ] && { echo '- steps:'; sed 's/^/    /' $OUT/flow/steps.txt; } >> $OUT/report.md
  else
    hb "build failed"; echo "- BUILD/PATCH FAILED (see apply.log / build.log)" >> $OUT/report.md
    tail -40 $OUT/apply.log $OUT/build.log >> $OUT/report.md 2>/dev/null
  fi
  publish $OUT $SHA
  LAST_ACTIVITY=$(date +%s)
done
