//go:build !windows

package main

import (
	"log"
	"os/exec"
	"runtime"
)

func displayProblem(message string) {
	log.Print(message)
	if runtime.GOOS == "darwin" {
		_ = exec.Command("/usr/bin/osascript", "-e", `on run argv
            display alert "Market Mind" message (item 1 of argv)
        end run`, message).Run()
	}
}
