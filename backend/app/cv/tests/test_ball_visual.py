import cv2
import numpy as np

from app.cv.ball_visual import localize_ball


def test_refines_coarse_heatmap_centre_using_image_pixels():
    image=np.full((1080,1920,3),(145,100,70),np.uint8)
    cv2.circle(image,(906,396),5,(50,240,210),-1)
    point=localize_ball(image,[900,400,None,.9])
    assert point['status']=='observed'
    assert abs(point['x']-906)<1 and abs(point['y']-396)<1
    manual=localize_ball(image,[900,400,None,1.],manual=True)
    assert manual=={'status':'observed','source':'manual','x':900.,'y':400.}


def test_line_shirt_and_missing_ball_do_not_create_a_detection():
    image=np.full((1080,1920,3),(145,100,70),np.uint8)
    cv2.line(image,(800,400),(1000,400),(255,255,255),4)
    assert localize_ball(image,[900,400])['status']=='uncertain'
    cv2.rectangle(image,(880,370),(930,430),(50,240,210),-1)
    assert localize_ball(image,[900,400])['status']=='uncertain'
    assert localize_ball(image,None)['status']=='uncertain'


def test_two_equally_plausible_balls_remain_uncertain():
    image=np.zeros((1080,1920,3),np.uint8)
    for x in (891,909):cv2.circle(image,(x,400),3,(50,240,210),-1)
    assert localize_ball(image,[900,400])['status']=='uncertain'


def test_tiny_shirt_highlight_cannot_pull_peak_ten_pixels_away():
    image=np.zeros((1080,1920,3),np.uint8)
    image[410:412,899:901]=(50,240,210)
    assert localize_ball(image,[900,400])['status']=='uncertain'


def test_nearby_fence_fleck_is_not_a_large_position_correction():
    image=np.zeros((1080,1920,3),np.uint8)
    image[384:388,900:905]=(50,240,210)
    assert localize_ball(image,[900,400])['status']=='uncertain'
