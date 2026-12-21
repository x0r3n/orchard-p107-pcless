/* SPDX-License-Identifier: GPL-2.0-only */
/* Copyright (where applicable) 2026 x0r3n */
#import <objc/NSObject.h>
#import <objc/runtime.h>
#include <dispatch/dispatch.h>
#include <stdio.h>
#include <sys/wait.h>

typedef struct { float x,y,w,h; } ORect;
extern int UIApplicationMain(int,char **,id,id);
@interface NSObject (LauncherUIKit)
+ (id)mainScreen;
+ (id)currentDevice;
+ (id)stringWithUTF8String:(const char *)text;
+ (id)colorWithRed:(float)r green:(float)g blue:(float)b alpha:(float)a;
+ (id)boldSystemFontOfSize:(float)s;
+ (id)systemFontOfSize:(float)s;
+ (id)buttonWithType:(long)t;
- (ORect)bounds;
- (id)initWithFrame:(ORect)r;
- (void)setFrame:(ORect)r;
- (void)setBackgroundColor:(id)c;
- (void)setTextColor:(id)c;
- (void)setFont:(id)f;
- (void)setText:(id)t;
- (void)setNumberOfLines:(long)n;
- (void)setTextAlignment:(long)n;
- (void)addSubview:(id)v;
- (void)setView:(id)v;
- (void)setRootViewController:(id)v;
- (void)makeKeyAndVisible;
- (void)setTitle:(id)t forState:(unsigned long)s;
- (void)setTitleColor:(id)c forState:(unsigned long)s;
- (id)titleLabel;
- (void)addTarget:(id)t action:(SEL)a forControlEvents:(unsigned long)e;
- (void)setEnabled:(BOOL)b;
- (void)setBatteryMonitoringEnabled:(BOOL)b;
- (float)batteryLevel;
@end
static id cls(const char *n) { return (id)objc_getClass(n); }
static id text(const char *s) { return [cls("NSString") stringWithUTF8String:s]; }
static id color(float r,float g,float b) { return [cls("UIColor") colorWithRed:r green:g blue:b alpha:1.0f]; }
static ORect rect(float x,float y,float w,float h) { ORect r={x,y,w,h}; return r; }
#define HELPER "/usr/libexec/omarchy-launcher-helper"
static int run(const char *cmd) {
    FILE *f=popen(cmd,"r"); char buf[256]; int s;
    if (!f) return -1;
    while(fread(buf,1,sizeof(buf),f)>0) {}
    s=pclose(f);
    return s>=0 && WIFEXITED(s) ? WEXITSTATUS(s) : -1;
}
static const char *message(int n) {
    switch(n) {
        case 0: return "Ready. Boot files verified.";
        case 10: return "Root unavailable. Activate the jailbreak.";
        case 11: return "Unsupported iPad model or iOS build.";
        case 12: return "Unsafe boot directory ownership or permissions.";
        case 13: return "Linux root or boot partition missing.";
        case 14: return "Boot file missing, modified, or not root-owned.";
        case 15: return "Diagnostic iBEC missing or changed.";
        case 16: return "Could not execute kloader.";
        default: return "Helper failed. Check jailbreak and installation.";
    }
}
@interface OmarchyApp : NSObject {
    id window,screen,controller,status,battery,boot,diagnostic,verify;
    BOOL busy;
    BOOL ready;
}
@end
@implementation OmarchyApp
- (id)label:(const char *)s frame:(ORect)r size:(float)z bold:(BOOL)b tint:(id)c {
    id v=[[cls("UILabel") alloc] initWithFrame:r];
    [v setText:text(s)]; [v setTextColor:c]; [v setNumberOfLines:0]; [v setTextAlignment:1];
    [v setFont:b ? [cls("UIFont") boldSystemFontOfSize:z] : [cls("UIFont") systemFontOfSize:z]];
    [screen addSubview:v]; return v;
}
- (id)button:(const char *)s frame:(ORect)r action:(SEL)a primary:(BOOL)p {
    id v=[cls("UIButton") buttonWithType:1]; [v setFrame:r];
    [v setTitle:text(s) forState:0];
    [v setTitleColor:p ? color(0.06f,0.10f,0.16f) : color(0.75f,0.85f,0.96f) forState:0];
    [v setBackgroundColor:p ? color(0.36f,0.88f,0.72f) : color(0.13f,0.19f,0.28f)];
    [[v titleLabel] setFont:[cls("UIFont") boldSystemFontOfSize:20]];
    [v addTarget:self action:a forControlEvents:64]; [screen addSubview:v]; return v;
}
- (void)buttons {
    float level=[[cls("UIDevice") currentDevice] batteryLevel];
    char b[80];
    if(level<0) snprintf(b,sizeof(b),"Battery: unavailable");
    else snprintf(b,sizeof(b),"Battery: %d%%  %s",(int)(level*100.0f+0.5f),level<0.20f?"(charge before boot)":"");
    [battery setText:text(b)];
    [boot setEnabled:!busy && ready && (level<0 || level>=0.20f)];
    [diagnostic setEnabled:!busy && ready && (level<0 || level>=0.20f)];
    [verify setEnabled:!busy];
}
- (void)start:(int)mode {
    if (busy) return;
    if(mode && !ready) return;
    float level=[[cls("UIDevice") currentDevice] batteryLevel];
    if(mode && level>=0 && level<0.20f) { [status setText:text("Charge to at least 20%.")]; return; }
    busy=YES; [self buttons];
    [status setText:text(mode==0?"Verifying boot files...":mode==1?"Starting Omarchy A...":"Starting recovery diagnostic...")];
    dispatch_async(dispatch_get_global_queue(0,0), ^{
        int rc=run(mode==0?HELPER " check":mode==1?HELPER " boot":HELPER " diagnostic");
        dispatch_async(dispatch_get_main_queue(), ^{
            busy=NO; ready=(mode==0 && rc==0);
            [status setText:text(mode && rc==0 ? "kloader returned. Verify before retrying." : message(rc))];
            [self buttons];
        });
    });
}
- (void)verifyTap:(id)sender { [self start:0]; }
- (void)bootTap:(id)sender { [self start:1]; }
- (void)diagnosticTap:(id)sender { [self start:2]; }
- (BOOL)application:(id)app didFinishLaunchingWithOptions:(id)opts {
    ORect r=[[cls("UIScreen") mainScreen] bounds];
    float w=r.w, x=(w-560.0f)/2.0f, top=(r.h-540.0f)/2.0f;
    if(x<24) x=24; if(top<28) top=28;
    float width=w-2*x;
    window=[[cls("UIWindow") alloc] initWithFrame:r];
    screen=[[cls("UIView") alloc] initWithFrame:r];
    [screen setBackgroundColor:color(0.06f,0.10f,0.16f)];
    controller=[[cls("UIViewController") alloc] init]; [controller setView:screen];
    [window setRootViewController:controller];
    id white=color(0.91f,0.95f,0.99f), dim=color(0.57f,0.68f,0.78f);
    [self label:"O M A R C H Y" frame:rect(x,top,width,58) size:38 bold:YES tint:white];
    [self label:"A  /  P107  /  LOCAL NAND" frame:rect(x,top+65,width,30) size:16 bold:YES tint:dim];
    status=[self label:"Checking boot files..." frame:rect(x,top+115,width,80) size:22 bold:NO tint:white];
    battery=[self label:"Battery" frame:rect(x,top+200,width,35) size:16 bold:NO tint:dim];
    boot=[self button:"Boot Omarchy A" frame:rect(x,top+252,width,72) action:@selector(bootTap:) primary:YES];
    verify=[self button:"Verify boot files" frame:rect(x,top+342,width,58) action:@selector(verifyTap:) primary:NO];
    diagnostic=[self button:"Diagnostic - recovery mode" frame:rect(x,top+414,width,58) action:@selector(diagnosticTap:) primary:NO];
    [self label:"Offline  |  iOS 9.3.6  |  Reboot to return to iOS" frame:rect(x,top+490,width,42) size:15 bold:NO tint:dim];
    [[cls("UIDevice") currentDevice] setBatteryMonitoringEnabled:YES];
    [window makeKeyAndVisible]; [self start:0]; return YES;
}
- (void)applicationDidBecomeActive:(id)app { [self buttons]; }
@end
int main(int argc,char **argv) { return UIApplicationMain(argc,argv,nil,text("OmarchyApp")); }
