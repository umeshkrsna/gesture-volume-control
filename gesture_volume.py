"""Webcam interface: MediaPipe Tasks Hand Landmarker, dry-run by default."""
import argparse
import csv
import json
from pathlib import Path
import time
from audio import Audio
from controller import Config, Controller, closed_fist, pinch_ratio

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',type=Path,required=True,help='Local hand_landmarker.task from the official MediaPipe model page')
    parser.add_argument('--config',type=Path,default=Path('calibration.json'))
    parser.add_argument('--camera',type=int,default=0);parser.add_argument('--control-system',action='store_true')
    parser.add_argument('--log',type=Path,help='Optional timing CSV; no frames or landmarks are stored')
    args=parser.parse_args()
    if not args.model.is_file():parser.error('Model file missing; see README for the official download reference')
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    settings=json.loads(args.config.read_text()) if args.config.exists() else {}
    config=Config(**settings);audio=Audio(args.control_system);controller=Controller(config,audio.volume,audio.muted)
    options=vision.HandLandmarkerOptions(base_options=python.BaseOptions(model_asset_path=str(args.model)),running_mode=vision.RunningMode.VIDEO,num_hands=1,min_hand_detection_confidence=0.7,min_tracking_confidence=0.7)
    cap=cv2.VideoCapture(args.camera)
    if not cap.isOpened():cap.release();parser.error('Camera unavailable. Check device index and OS permissions')
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,640);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
    log_file=None;last_ms=-1;paused=False
    try:
        if args.log:
            args.log.parent.mkdir(parents=True,exist_ok=True);log_file=args.log.open('w',newline='',encoding='utf-8')
            writer=csv.DictWriter(log_file,fieldnames=['frame','processing_ms','hand_detected','volume','muted','mode']);writer.writeheader()
        with vision.HandLandmarker.create_from_options(options) as detector:
            frame_number=0
            while True:
                start=time.perf_counter();ok,frame=cap.read()
                if not ok:raise RuntimeError('Camera read failed')
                frame=cv2.flip(frame,1);height,width=frame.shape[:2]
                image=mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
                timestamp=max(last_ms+1,int(start*1000));last_ms=timestamp
                result=detector.detect_for_video(image,timestamp)
                points=[(p.x*width,p.y*height) for p in result.hand_landmarks[0]] if result.hand_landmarks else []
                ratio=None
                if points:
                    try:ratio=pinch_ratio(points)
                    except ValueError:points=[]
                state=controller.update(time.perf_counter(),ratio,closed_fist(points),bool(points),paused)
                if state['emit']:audio.apply(state['volume'],state['muted'])
                if points:
                    for p in points:cv2.circle(frame,(round(p[0]),round(p[1])),3,(110,225,130),-1)
                    cv2.line(frame,tuple(map(round,points[4])),tuple(map(round,points[8])),(110,225,130),2)
                processing_ms=(time.perf_counter()-start)*1000
                lines=[('SYSTEM AUDIO' if args.control_system else 'DRY RUN - audio unchanged'),f"Volume {state['volume']:.0%} | {'MUTED' if state['muted'] else 'unmuted'} | {state['event']}",f"Frame processing: {processing_ms:.1f} ms (not audio latency)",'Q: quit | Space: pause | C: print calibration ratio']
                for i,text in enumerate(lines):
                    y=25+i*27;cv2.rectangle(frame,(0,y-21),(width,y+6),(20,30,25),-1);cv2.putText(frame,text,(10,y),cv2.FONT_HERSHEY_SIMPLEX,0.48,(240,245,240),1)
                if log_file:writer.writerow(dict(frame=frame_number,processing_ms=round(processing_ms,4),hand_detected=bool(points),volume=state['volume'],muted=state['muted'],mode='system' if args.control_system else 'dry-run'))
                cv2.imshow('Gesture Volume Control',frame);frame_number+=1
                key=cv2.waitKey(1)&0xff
                if key==ord('q'):break
                if key==ord(' '):paused=not paused
                if key==ord('c') and ratio is not None:print(f'Pinch/palm ratio: {ratio:.4f}')
    finally:
        cap.release();cv2.destroyAllWindows()
        if log_file:log_file.close()
        audio.restore()

if __name__=='__main__':main()
