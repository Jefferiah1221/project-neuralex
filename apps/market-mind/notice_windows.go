package main

import (
	"syscall"
	"unsafe"
)

func displayProblem(message string) {
	caption, _ := syscall.UTF16PtrFromString("Market Mind")
	text, _ := syscall.UTF16PtrFromString(message)
	api := syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW")
	api.Call(0, uintptr(unsafe.Pointer(text)), uintptr(unsafe.Pointer(caption)), 0x30)
}
